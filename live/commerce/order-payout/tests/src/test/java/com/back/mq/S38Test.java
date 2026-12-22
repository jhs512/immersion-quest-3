package com.back.mq;

import com.back.practice.L35AdminPayment;
import com.back.practice.L38Shortfall;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class S38Test {
    @Test
    void shortfallFromNumbers() {
        assertThat(L38Shortfall.shortfall(25_000, 5_000, 3_000)).isEqualTo(17_000);
        assertThat(L38Shortfall.shortfall(25_000, 5_000, 19_000)).isEqualTo(1_000);
        assertThat(L38Shortfall.shortfall(25_000, 0, 25_000)).isZero();
        assertThat(L38Shortfall.shortfall(10_000, 0, 50_000)).isZero();
        assertThat(L35AdminPayment.class).as("35강 파일은 비교용으로 남아 있어요").isNotNull();
    }
}
