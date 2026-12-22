package com.back.mq;

import com.back.global.exception.DomainException;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class S08Test extends MqSpringTest {
    @Test
    void facadeReturnsNickname() {
        assertThat(memberFacade.getNickname("user1")).isEqualTo("유저1");
        assertThat(memberFacade.getNickname("admin")).isEqualTo("관리자");
        assertThatThrownBy(() -> memberFacade.getNickname("t08-nobody"))
                .as("없는 회원이면 DomainException 404-1")
                .isInstanceOfSatisfying(DomainException.class, e -> assertThat(e.getResultCode()).isEqualTo("404-1"));
    }
}
