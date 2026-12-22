package com.back.mq;

import com.back.practice.L49Pipeline;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class S49Test {
    @Test
    void collectThenComplete() {
        assertThat(L49Pipeline.steps()).containsExactly("collect", "complete");
        assertThat(L49Pipeline.run(List.of(2_500L, 22_500L))).as("모은 금액이 같은 실행에서 지급돼요").isEqualTo(25_000);
        assertThat(L49Pipeline.run(List.of())).isZero();
    }
}
