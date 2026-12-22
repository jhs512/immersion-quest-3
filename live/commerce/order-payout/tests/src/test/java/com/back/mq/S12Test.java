package com.back.mq;

import com.back.global.exception.DomainException;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class S12Test extends MqSpringTest {
    @Test
    void duplicateJoinIsRejectedFirst() {
        join("t12");
        assertThatThrownBy(() -> join("t12"))
                .as("DB 오류가 아니라 DomainException 409-1이 먼저 나와야 해요")
                .isInstanceOfSatisfying(DomainException.class, e -> assertThat(e.getResultCode()).isEqualTo("409-1"));
        assertThat(count("select count(*) from MEMBER_MEMBER where username = 't12'")).isEqualTo(1);
    }
}
