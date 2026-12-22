package com.back.mq;

import com.back.boundedContext.market.app.MarketFacade;
import com.back.boundedContext.market.domain.Cart;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;

import static org.assertj.core.api.Assertions.assertThat;

class S36Test extends MqSpringTest {
    @Autowired
    MarketFacade marketFacade;

    HttpResponse<String> confirm(int orderId, String tossOrderId, long amount) throws Exception {
        String body = "{\"paymentKey\":\"practice-ok\",\"orderId\":\"%s\",\"amount\":%d}".formatted(tossOrderId, amount);
        return HttpClient.newHttpClient().send(
                HttpRequest.newBuilder(URI.create(baseUrl() + "/api/v1/market/orders/" + orderId + "/payment/confirm/by/tossPayments"))
                        .header("Content-Type", "application/json")
                        .POST(HttpRequest.BodyPublishers.ofString(body)).build(),
                HttpResponse.BodyHandlers.ofString());
    }

    @Test
    void rejectsOtherOrderNumberBeforeApproval() throws Exception {
        int buyerId = join("t36");
        int orderId = tx().execute(s -> {
            Cart cart = marketFacade.findCartByBuyer(marketFacade.findMemberByUsername("t36").orElseThrow()).orElseThrow();
            cart.addItem(marketFacade.findProductById(1).orElseThrow());
            return marketFacade.createOrder(cart).getData().getId();
        });
        long price = count("select sale_price from MARKET_ORDER where id = ?", orderId);

        HttpResponse<String> wrong = confirm(orderId, "order-999999-x", price);
        assertThat(wrong.statusCode()).as("다른 주문 번호는 400").isEqualTo(400);
        assertThat(wrong.body()).contains("400-5");
        assertThat(count("select count(*) from MARKET_ORDER where id = ? and request_payment_date is null and payment_date is null", orderId))
                .as("거절된 요청은 주문을 건드리지 않아요").isEqualTo(1);
        assertThat(count("select balance from CASH_WALLET where holder_id = ?", buyerId)).as("카드 금액도 충전되지 않아요").isZero();

        HttpResponse<String> right = confirm(orderId, "order-" + orderId + "-mq", price);
        assertThat(right.statusCode()).as("맞는 주문 번호는 통과").isEqualTo(200);
        assertThat(count("select count(*) from MARKET_ORDER where id = ? and payment_date is not null", orderId))
                .as("결제 완료까지 이어져요").isEqualTo(1);
    }
}
