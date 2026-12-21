package com.back;

import java.util.function.Consumer;
import java.util.function.Supplier;

import org.junit.jupiter.api.Test;
import static org.assertj.core.api.Assertions.assertThat;

// 서버를 켜기 전 한 파일 안에서 연결 방향을 비교해요.
// 각 테스트는 다른 테스트의 저장 상태를 읽지 않아요.
class BoundaryPracticeTest {
    static final class Member {
        int score;
        int pointsPerPost = 5;
        String tip() { return "90일"; }
    }

    // 4강. 글 쪽이 회원 규칙을 기억해서 회원 정책만 바꾸면 어긋나요.
    void writeDirectly(Member author) {
        author.score += 3;
    }

    // 6강. 글은 일어난 일만 전해요. 이 짧은 예제는 호출 방향만 보여 줘요.
    record Written(int authorId) {}
    void writeAndNotify(Consumer<Written> inbox) {
        inbox.accept(new Written(4));
    }

    @Test
    void score() {
        Member before = new Member();
        writeDirectly(before);
        assertThat(before.score).isEqualTo(3);

        Member after = new Member();
        // 이제 회원 쪽에서 점수를 바꿀 수 있어요.
        writeAndNotify(event -> {
            if (event.authorId() == 4) after.score += after.pointsPerPost;
        });
        assertThat(after.score).isEqualTo(5);
    }

    // 13강. 팁을 바로 받지만 글이 회원 구현을 직접 불러요.
    String directTip(Member member) {
        return "작성 완료 · " + member.tip();
    }

    // 14강. 글 쪽은 요청하고 답을 받는 약속만 알아요.
    // 실제 앱의 PostWriteUseCase에서는 MemberApiClient가 이 일을 해요.
    String reply(Supplier<String> requestTip) {
        return "작성 완료 · " + requestTip.get();
    }

    @Test
    void tip() {
        assertThat(directTip(new Member())).isEqualTo("작성 완료 · 90일");
        assertThat(reply(() -> "60일")).isEqualTo("작성 완료 · 60일");
    }

    record Requested(long price, long credit) {}

    // 35강. 관리자가 직접 계산만 하려 해도 요청 이벤트 전체가 필요해요.
    long shortfallBefore(Requested event, long balance) {
        return Math.max(0, event.price() - (balance + event.credit()));
    }

    // 38강. 입구에서 꺼낸 금액을 받아요. 지급 없이 계산만 시험할 수 있어요.
    long shortfallAfter(long price, long credit, long balance) {
        return Math.max(0, price - (balance + credit));
    }

    @Test
    void shortfall() {
        Requested request = new Requested(25_000, 5_000);
        assertThat(shortfallBefore(request, 3_000)).isEqualTo(17_000);
        assertThat(shortfallAfter(25_000, 5_000, 3_000)).isEqualTo(17_000);
        assertThat(shortfallAfter(25_000, 5_000, 20_000)).isZero();
    }
}
