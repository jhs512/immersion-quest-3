package com.back.mq;

import com.back.practice.L01JoinAll;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class S01Test extends MqSpringTest {
    @Autowired
    L01JoinAll l01;

    @Test
    void joinAllIsOneTransaction() {
        l01.joinAll(List.of("t01a", "t01b", "t01c"));
        assertThat(count("select count(*) from MEMBER_MEMBER where username in ('t01a','t01b','t01c')"))
                .as("세 명이 MEMBER_MEMBER 표에 저장돼야 해요").isEqualTo(3);
        assertThat(count("select count(*) from POST_MEMBER where username in ('t01a','t01b','t01c')"))
                .as("가입이 확정되면 글 쪽 사본도 생겨요").isEqualTo(3);

        assertThatThrownBy(() -> l01.joinAll(List.of("t01x", "t01y", "t01x")))
                .as("같은 이름이 두 번 나오면 실패해야 해요").isInstanceOf(RuntimeException.class);
        assertThat(count("select count(*) from MEMBER_MEMBER where username in ('t01x','t01y')"))
                .as("중간에 실패하면 앞에서 가입한 t01x, t01y도 남지 않아야 해요(@Transactional)").isZero();
    }
}
