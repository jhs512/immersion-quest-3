package com.back;

import com.back.boundedContext.market.app.MarketFacade;
import com.back.shared.cash.event.CashOrderPaymentFailedEvent;
import com.back.shared.market.out.TossPaymentsService;
import org.junit.jupiter.api.MethodOrderer;
import org.junit.jupiter.api.Order;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestMethodOrder;
import org.springframework.batch.core.job.Job;
import org.springframework.batch.core.job.JobExecution;
import org.springframework.batch.core.job.parameters.JobParameters;
import org.springframework.batch.core.job.parameters.JobParametersBuilder;
import org.springframework.batch.core.launch.JobInstanceAlreadyCompleteException;
import org.springframework.batch.core.launch.JobOperator;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.bean.override.mockito.MockitoSpyBean;
import org.springframework.test.context.event.ApplicationEvents;
import org.springframework.test.context.event.RecordApplicationEvents;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;

/**
 * 실제로 띄운 앱(H2 메모리 DB, 실제 HTTP 포트)으로 주문 → 결제 → 정산 후보 → 정산 항목 → 배치 지급을 따라가요.
 *
 * <p>초기화 러너(MemberDataInit → CashDataInit → MarketDataInit → PayoutDataInit)가 만든 상태에서 시작해요.
 * 모듈 사이 호출(지갑 잔액, 주문 품목 조회)도 이 포트로 오가므로 DEFINED_PORT가 필요해요.
 * 결제 승인은 네트워크 없는 대역(TossPaymentsService)이 처리하고, 받는 키는 {@code practice-ok} 하나예요.
 *
 * <p>테스트는 같은 앱 상태를 이어서 쓰므로 순서를 고정해요. 그래도 초기 상태 검사 뒤에는
 * 가능한 한 "실행 전 값 → 실행 후 값"의 차이로 판정해서 앞 테스트가 실패해도 원인이 섞이지 않게 해요.
 */
@SpringBootTest(
        webEnvironment = SpringBootTest.WebEnvironment.DEFINED_PORT,
        properties = {
                // 개발 서버(18081)와 겹치지 않는 테스트 전용 포트예요. internalBackUrl도 이 값을 따라가요.
                "server.port=18281",
                // 다른 실행과 메모리 DB를 공유하지 않도록 이름을 따로 줘요.
                "spring.datasource.url=jdbc:h2:mem:order_payout_it;MODE=MySQL;DB_CLOSE_DELAY=-1"
        }
)
@RecordApplicationEvents
@TestMethodOrder(MethodOrderer.OrderAnnotation.class)
class OrderPayoutIntegrationTest {
    // MemberDataInit이 가입시키는 순서대로 번호가 매겨져요. 지갑 번호도 회원 번호와 같아요.
    private static final int SYSTEM = 1;
    private static final int HOLDING = 2;
    private static final int ADMIN = 3;
    private static final int USER1 = 4;
    private static final int USER2 = 5;
    private static final int USER3 = 6;

    private static final String JOB_NAME = "payoutCollectItemsAndCompletePayoutsJob";

    private final HttpClient http = HttpClient.newHttpClient();

    @Value("${server.port}")
    private int port;

    @Autowired
    private JdbcTemplate jdbc;

    @Autowired
    private MarketFacade marketFacade;

    @Autowired
    private PlatformTransactionManager transactionManager;

    @Autowired
    private JobOperator jobOperator;

    @Autowired
    private Job payoutCollectItemsAndCompletePayoutsJob;

    @Autowired
    private ApplicationEvents applicationEvents;

    // 진짜 대역을 그대로 쓰되, 몇 번 불렸는지만 세요.
    @MockitoSpyBean
    private TossPaymentsService tossPaymentsService;

    // ───────────────────────── 1. 초기화가 만든 상태 ─────────────────────────

    @Test
    @Order(0)
    void 회원_사본과_댓글_점수를_대조하고_빈_장바구니를_확인한다() {
        // 3강의 예제 커밋은 댓글 7의 작성자가 user3예요.
        assertThat(count("select count(*) from MEMBER_MEMBER")).isEqualTo(6);
        assertThat(count("select count(*) from POST_POST")).isEqualTo(6);
        assertThat(count("select count(*) from POST_POST_COMMENT")).isEqualTo(8);
        assertThat(count("select count(*) from MARKET_PRODUCT")).isEqualTo(6);
        for (String table : new String[]{"MEMBER_MEMBER", "POST_MEMBER", "CASH_MEMBER", "MARKET_MEMBER", "PAYOUT_MEMBER"}) {
            assertThat(count("select count(*) from " + table)).isEqualTo(6);
            assertThat(jdbc.queryForList("select activity_score from " + table + " where id >= 4 order by id", Integer.class))
                    .as(table).containsExactly(11, 9, 6);
        }
        // 첫 장바구니는 주문 직후 다시 네 건을 담고, 나머지 둘은 비워 둬요.
        assertThat(jdbc.queryForList("select items_count from MARKET_CART where id >= 4 order by id", Integer.class))
                .containsExactly(4, 0, 0);
    }

    @Test
    @Order(1)
    void 초기화_러너가_주문1을_결제하고_정산까지_마친다() {
        // 주문 1(user1, 상품 1~4 = 70,000원)만 결제됐고 주문 2·3은 아직 요청 전이에요.
        assertThat(orderRow(1).get("sale_price")).isEqualTo(70_000L);
        assertThat(orderRow(1).get("request_payment_date")).isNotNull();
        assertThat(orderRow(1).get("payment_date")).isNotNull();
        for (int orderId : new int[]{2, 3}) {
            assertThat(orderRow(orderId).get("request_payment_date")).isNull();
            assertThat(orderRow(orderId).get("payment_date")).isNull();
        }

        // 품목 4개 × (판매 대금 + 수수료) = 후보 8건이고, 모두 정산 항목으로 옮겨졌어요.
        assertThat(candidateCountOfOrder(1)).isEqualTo(8);
        assertThat(count("select count(*) from PAYOUT_PAYOUT_CANDIDATE_ITEM where payout_item_id is null")).isZero();
        assertThat(count("select count(*) from PAYOUT_PAYOUT_ITEM")).isEqualTo(8);

        // PayoutDataInit이 수수료 2건(1,000 + 1,500)을 먼저 모아 지급하고, 나머지 6건은 배치가 처리했어요.
        // 수수료: 1,000·1,500·2,000·2,500 / 판매 대금(90%): user1 9,000+13,500+18,000, user2 22,500
        assertThat(completedPayouts()).containsExactlyInAnyOrder(
                SYSTEM + ":2500",
                SYSTEM + ":4500",
                USER1 + ":40500",
                USER2 + ":22500"
        );
        // 지급이 끝난 수령인에게는 새 정산서가 하나 열려요. 수령인마다 열린 정산서는 언제나 한 개예요.
        assertThat(jdbc.queryForList(
                "select count(*) from PAYOUT_PAYOUT where payout_date is null group by payee_id", Long.class
        )).hasSize(6).containsOnly(1L);
        assertThat(count("select count(*) from PAYOUT_PAYOUT where payout_date is null and amount <> 0")).isZero();

        // 지갑: user1 300,000 − 70,000 + 40,500, user2 150,000 + 22,500, 시스템은 수수료 7,000.
        assertThat(balance(SYSTEM)).isEqualTo(7_000);
        assertThat(balance(HOLDING)).isZero();
        assertThat(balance(ADMIN)).isZero();
        assertThat(balance(USER1)).isEqualTo(270_500);
        assertThat(balance(USER2)).isEqualTo(172_500);
        assertThat(balance(USER3)).isZero();

        // 임시 보관 지갑은 70,000원을 받았다가 네 번 나눠 모두 내보냈어요.
        assertThat(count("select count(*) from CASH_CASH_LOG where wallet_id = ?", HOLDING)).isEqualTo(5);
        assertThat(cashLogAmount(HOLDING, "임시보관__주문결제", 1)).isEqualTo(70_000);

        // 배치 실행 이력: 한 번, 완료. 이번 실행이 쓴 수는 수집 6건, 지급 3건이에요(업무 표의 전체 8건과 다른 칸이에요).
        List<Map<String, Object>> executions = jobExecutions();
        assertThat(executions).hasSize(1);
        Object executionId = executions.getFirst().get("job_execution_id");
        assertThat(executions.getFirst().get("status")).isEqualTo("COMPLETED");
        assertThat(stepWriteCount(executionId, "payoutCollectItemsStep")).isEqualTo(6);
        assertThat(stepWriteCount(executionId, "payoutCompletePayouts")).isEqualTo(3);
    }

    // ───────────────────────── 2. 승인 전에 막히는 요청 ─────────────────────────

    @Test
    @Order(2)
    void 틀린_결제키는_대역이_거절하고_주문과_지갑이_그대로다() throws Exception {
        Snapshot before = snapshot(2);

        HttpResponse<String> response = confirm(2, "practice-no", "order-2-wrong-key", 0);

        assertThat(response.statusCode()).isEqualTo(400);
        // 앞의 검사는 모두 통과해 대역까지 갔고, 대역이 거절했어요.
        verify(tossPaymentsService, times(1)).confirmCardPayment("practice-no", "order-2-wrong-key", 0L);
        assertThat(snapshot(2)).isEqualTo(before);
    }

    @Test
    @Order(3)
    void 주문번호가_다르면_승인을_부르지_않는다() throws Exception {
        Snapshot before = snapshot(2);

        // 경로는 2번 주문인데 승인 요청의 주문번호는 3번이에요.
        HttpResponse<String> response = confirm(2, "practice-ok", "order-3-mismatch", 0);

        assertThat(response.statusCode()).isEqualTo(400);
        verify(tossPaymentsService, never()).confirmCardPayment(anyString(), anyString(), anyLong());
        assertThat(snapshot(2)).isEqualTo(before);
    }

    @Test
    @Order(4)
    void 잔액과_승인금액을_합쳐도_모자라면_승인을_부르지_않는다() throws Exception {
        Snapshot before = snapshot(3);

        // user3은 잔액 0원, 주문 3은 25,000원이에요. 10,000원만 승인받겠다고 하면 15,000원이 모자라요.
        HttpResponse<String> response = confirm(3, "practice-ok", "order-3-short", 10_000);

        assertThat(response.statusCode()).isEqualTo(400);
        verify(tossPaymentsService, never()).confirmCardPayment(anyString(), anyString(), anyLong());
        assertThat(snapshot(3)).isEqualTo(before);
    }

    // ───────────────────────── 3. HTTP로 결제 성공과 중복 요청 ─────────────────────────

    @Test
    @Order(5)
    void practice_ok로_승인되면_주문이_결제되고_정산_후보가_생긴다() throws Exception {
        long user2Before = balance(USER2);
        long holdingBefore = balance(HOLDING);
        assertThat(orderRow(2).get("sale_price")).isEqualTo(45_000L);

        // user2 잔액이 충분하므로 PG 승인 금액은 0원이에요.
        HttpResponse<String> response = confirm(2, "practice-ok", "order-2-ok", 0);

        // 응답의 202-1은 "결제 프로세스 접수"예요. 완료 여부는 주문의 완료 시각으로 따로 봐요.
        assertThat(response.statusCode()).as(response.body()).isBetween(200, 299);
        assertThat(response.body()).contains("202-1");
        verify(tossPaymentsService, times(1)).confirmCardPayment("practice-ok", "order-2-ok", 0L);

        // 요청 시각과 완료 시각이 둘 다 남아야 해요.
        Map<String, Object> order = orderRow(2);
        assertThat(order.get("request_payment_date")).as("결제 요청 시각").isNotNull();
        assertThat(order.get("payment_date")).as("결제 완료 시각").isNotNull();

        // 지갑: user2에서 45,000원이 빠져 임시 보관 지갑으로 갔어요.
        assertThat(balance(USER2)).isEqualTo(user2Before - 45_000);
        assertThat(balance(HOLDING)).isEqualTo(holdingBefore + 45_000);
        assertThat(cashLogAmount(USER2, "사용__주문결제", 2)).isEqualTo(-45_000);
        assertThat(cashLogAmount(HOLDING, "임시보관__주문결제", 2)).isEqualTo(45_000);

        // 품목 3개 × 2 = 후보 6건. 대기 기간(14일) 전이라 아직 정산 항목으로 옮겨지지 않아요.
        assertThat(candidateCountOfOrder(2)).isEqualTo(6);
        assertThat(count("""
                select count(*) from PAYOUT_PAYOUT_CANDIDATE_ITEM
                where payout_item_id is not null
                  and rel_id in (select id from MARKET_ORDER_ITEM where order_id = ?)
                """, 2)).isZero();
    }

    @Test
    @Order(6)
    void 이미_결제된_주문을_다시_승인하면_거절하고_두_번_빼지_않는다() throws Exception {
        Snapshot before = snapshot(2);
        long candidatesBefore = candidateCountOfOrder(2);

        HttpResponse<String> response = confirm(2, "practice-ok", "order-2-ok", 0);

        assertThat(response.statusCode()).isEqualTo(400);
        verify(tossPaymentsService, never()).confirmCardPayment(anyString(), anyString(), anyLong());
        assertThat(snapshot(2)).isEqualTo(before);
        assertThat(candidateCountOfOrder(2)).isEqualTo(candidatesBefore);
    }

    // ───────────────────────── 4. 지갑 처리 실패 → 요청 취소 → 재시도 ─────────────────────────

    @Test
    @Order(7)
    void 지갑_처리가_실패하면_요청이_풀리고_다시_결제할_수_있다() throws Exception {
        long user3Before = balance(USER3);
        long holdingBefore = balance(HOLDING);

        // HTTP 입구는 잔액 부족을 미리 막으므로, 관리자 경로처럼 업무 창구를 직접 불러 지갑 쪽 실패를 만들어요.
        // 주문 3은 25,000원인데 PG 승인 금액을 10,000원으로 넘겨요.
        new TransactionTemplate(transactionManager).executeWithoutResult(status -> {
            var order = marketFacade.findOrderById(3).orElseThrow();
            marketFacade.requestPayment(order, 10_000);
        });

        // 충전은 기록되지만 결제는 되지 않아요. 외부 결제 환불은 이 흐름의 일이 아니에요.
        assertThat(balance(USER3)).isEqualTo(user3Before + 10_000);
        assertThat(cashLogAmount(USER3, "충전__PG결제_토스페이먼츠", 3)).isEqualTo(10_000);
        assertThat(balance(HOLDING)).isEqualTo(holdingBefore);

        // 실패 알림: 부족액은 충전 뒤 잔액 기준(25,000 − 10,000 = 15,000)이고, 문구에 주문 번호가 들어가요.
        List<CashOrderPaymentFailedEvent> failed = applicationEvents.stream(CashOrderPaymentFailedEvent.class).toList();
        assertThat(failed).hasSize(1);
        assertThat(failed.getFirst().getShortfallAmount()).isEqualTo(15_000);
        assertThat(failed.getFirst().getMsg()).contains("3번");

        // 실패 알림을 받은 주문 쪽은 요청 시각을 비워요. 그래야 "결제 진행중"에 갇히지 않아요.
        assertThat(orderRow(3).get("request_payment_date")).isNull();
        assertThat(orderRow(3).get("payment_date")).isNull();
        assertThat(candidateCountOfOrder(3)).isZero();

        // 재시도: 잔액 10,000 + 승인 15,000 = 25,000으로 이번에는 결제돼요.
        HttpResponse<String> retry = confirm(3, "practice-ok", "order-3-retry", 15_000);

        assertThat(retry.statusCode()).as(retry.body()).isBetween(200, 299);
        verify(tossPaymentsService, times(1)).confirmCardPayment("practice-ok", "order-3-retry", 15_000L);
        assertThat(orderRow(3).get("payment_date")).isNotNull();
        assertThat(balance(USER3)).isEqualTo(user3Before);
        assertThat(balance(HOLDING)).isEqualTo(holdingBefore + 25_000);
        assertThat(candidateCountOfOrder(3)).isEqualTo(4);
    }

    // ───────────────────────── 5. 배치: 대기 기간, 수집 → 지급, 재실행 ─────────────────────────

    @Test
    @Order(8)
    void 배치는_대기_기간이_지난_후보만_모아_한_번만_지급한다() throws Exception {
        // 앞 테스트와 상관없이 쓰도록 새 주문을 업무 창구로 만들어 결제해요(MarketDataInit과 같은 방식).
        // user1 장바구니에는 초기화 때 다시 담아 둔 상품 1~4(70,000원)가 있어요.
        int orderId = new TransactionTemplate(transactionManager).execute(status -> {
            var buyer = marketFacade.findMemberByUsername("user1").orElseThrow();
            var cart = marketFacade.findCartByBuyer(buyer).orElseThrow();
            var order = marketFacade.createOrder(cart).getData();
            marketFacade.requestPayment(order, 0);
            return order.getId();
        });
        assertThat(orderRow(orderId).get("sale_price")).isEqualTo(70_000L);
        assertThat(orderRow(orderId).get("payment_date")).isNotNull();
        assertThat(candidateCountOfOrder(orderId)).isEqualTo(8);

        long system0 = balance(SYSTEM), holding0 = balance(HOLDING), user1_0 = balance(USER1), user2_0 = balance(USER2);
        // 결제 직후: user1 −70,000, 임시 보관 +70,000
        assertThat(cashLogAmount(USER1, "사용__주문결제", orderId)).isEqualTo(-70_000);

        // ① 대기 기간 전에 돌리면 아무것도 모으지 않아요.
        JobExecution early = runJob("it-before-ready");
        assertThat(jobStatus(early)).isEqualTo("COMPLETED");
        assertThat(stepWriteCount(early.getId(), "payoutCollectItemsStep")).isZero();
        assertThat(stepWriteCount(early.getId(), "payoutCompletePayouts")).isZero();
        assertThat(balance(USER1)).isEqualTo(user1_0);

        // ② 이 주문의 후보만 결제일을 15일 전으로 옮겨 대기 기간을 넘겨요.
        jdbc.update("""
                update PAYOUT_PAYOUT_CANDIDATE_ITEM set payment_date = ?
                where rel_id in (select id from MARKET_ORDER_ITEM where order_id = ?)
                """, Timestamp.valueOf(LocalDateTime.now().minusDays(15)), orderId);

        long completedBefore = count("select count(*) from PAYOUT_PAYOUT where payout_date is not null");
        JobExecution ready = runJob("it-after-ready");

        // 수집 8건 → 수령인 3명(시스템, user1, user2)의 정산서 3개 지급
        assertThat(jobStatus(ready)).isEqualTo("COMPLETED");
        assertThat(stepWriteCount(ready.getId(), "payoutCollectItemsStep")).isEqualTo(8);
        assertThat(stepWriteCount(ready.getId(), "payoutCompletePayouts")).isEqualTo(3);
        assertThat(count("""
                select count(*) from PAYOUT_PAYOUT_CANDIDATE_ITEM
                where payout_item_id is null
                  and rel_id in (select id from MARKET_ORDER_ITEM where order_id = ?)
                """, orderId)).isZero();
        assertThat(count("select count(*) from PAYOUT_PAYOUT where payout_date is not null"))
                .isEqualTo(completedBefore + 3);

        // 지갑: 임시 보관에서 70,000원이 나가 수수료 7,000 / user1 40,500 / user2 22,500으로 나뉘어요.
        assertThat(balance(SYSTEM)).isEqualTo(system0 + 7_000);
        assertThat(balance(USER1)).isEqualTo(user1_0 + 40_500);
        assertThat(balance(USER2)).isEqualTo(user2_0 + 22_500);
        assertThat(balance(HOLDING)).isEqualTo(holding0 - 70_000);
        // 지급이 끝나도 수령인마다 열린 정산서는 한 개예요.
        assertThat(jdbc.queryForList(
                "select count(*) from PAYOUT_PAYOUT where payout_date is null group by payee_id", Long.class
        )).containsOnly(1L);

        // ③ 같은 회차(같은 파라미터)는 다시 시작되지 않아요.
        assertThatThrownBy(() -> runJob("it-after-ready"))
                .isInstanceOf(JobInstanceAlreadyCompleteException.class);

        // ④ 새 회차로 돌려도 이미 반영한 후보는 다시 모으지 않으므로 두 번 지급하지 않아요.
        JobExecution again = runJob("it-after-ready-again");
        assertThat(jobStatus(again)).isEqualTo("COMPLETED");
        assertThat(stepWriteCount(again.getId(), "payoutCollectItemsStep")).isZero();
        assertThat(stepWriteCount(again.getId(), "payoutCompletePayouts")).isZero();
        assertThat(balance(SYSTEM)).isEqualTo(system0 + 7_000);
        assertThat(balance(USER1)).isEqualTo(user1_0 + 40_500);
        assertThat(balance(USER2)).isEqualTo(user2_0 + 22_500);
        assertThat(balance(HOLDING)).isEqualTo(holding0 - 70_000);
    }

    // ───────────────────────── 도우미 ─────────────────────────

    /** 결제 승인 확인 API를 실제 포트로 불러요. */
    private HttpResponse<String> confirm(int orderId, String paymentKey, String pgOrderId, int amount) throws Exception {
        String body = """
                {"paymentKey":"%s","orderId":"%s","amount":%d}
                """.formatted(paymentKey, pgOrderId, amount);

        HttpRequest request = HttpRequest.newBuilder(URI.create(
                        "http://127.0.0.1:%d/api/v1/market/orders/%d/payment/confirm/by/tossPayments".formatted(port, orderId)))
                .header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(body))
                .build();

        return http.send(request, HttpResponse.BodyHandlers.ofString());
    }

    private JobExecution runJob(String runDate) throws Exception {
        JobParameters parameters = new JobParametersBuilder()
                .addString("runDate", runDate)
                .toJobParameters();

        return jobOperator.start(payoutCollectItemsAndCompletePayoutsJob, parameters);
    }

    private String jobStatus(JobExecution execution) {
        return jdbc.queryForObject(
                "select status from BATCH_JOB_EXECUTION where job_execution_id = ?", String.class, execution.getId());
    }

    private List<Map<String, Object>> jobExecutions() {
        return jdbc.queryForList("""
                select e.job_execution_id, e.status
                from BATCH_JOB_EXECUTION e
                join BATCH_JOB_INSTANCE i on e.job_instance_id = i.job_instance_id
                where i.job_name = ?
                order by e.job_execution_id
                """, JOB_NAME);
    }

    private long stepWriteCount(Object jobExecutionId, String stepName) {
        return count(
                "select write_count from BATCH_STEP_EXECUTION where job_execution_id = ? and step_name = ?",
                jobExecutionId, stepName);
    }

    private long balance(int holderId) {
        return count("select balance from CASH_WALLET where holder_id = ?", holderId);
    }

    private long cashLogAmount(int holderId, String eventType, int relId) {
        return count("""
                select coalesce(sum(amount), 0) from CASH_CASH_LOG
                where wallet_id = ? and event_type = ? and rel_id = ?
                """, holderId, eventType, relId);
    }

    private Map<String, Object> orderRow(int orderId) {
        // queryForMap의 키는 대소문자를 가리지 않아요.
        return jdbc.queryForMap(
                "select sale_price, request_payment_date, payment_date, cancel_date from MARKET_ORDER where id = ?",
                orderId);
    }

    private long candidateCountOfOrder(int orderId) {
        return count("""
                select count(*) from PAYOUT_PAYOUT_CANDIDATE_ITEM
                where rel_id in (select id from MARKET_ORDER_ITEM where order_id = ?)
                """, orderId);
    }

    private List<String> completedPayouts() {
        return jdbc.queryForList(
                "select concat(payee_id, ':', amount) from PAYOUT_PAYOUT where payout_date is not null", String.class);
    }

    private long count(String sql, Object... args) {
        Long value = jdbc.queryForObject(sql, Long.class, args);
        return value == null ? 0 : value;
    }

    /** 거절된 요청 앞뒤로 바뀌면 안 되는 값들이에요. */
    private record Snapshot(Map<String, Object> order, long buyerBalance, long holdingBalance, long candidates,
                            long cashLogs) {
    }

    private Snapshot snapshot(int orderId) {
        int buyerId = (int) count("select buyer_id from MARKET_ORDER where id = ?", orderId);

        return new Snapshot(
                orderRow(orderId),
                balance(buyerId),
                balance(HOLDING),
                candidateCountOfOrder(orderId),
                count("select count(*) from CASH_CASH_LOG")
        );
    }
}
