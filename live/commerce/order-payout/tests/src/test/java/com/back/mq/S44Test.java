package com.back.mq;

import com.back.practice.L44Split;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class S44Test {
    @Test
    void feeAndSellerShare() {
        assertThat(L44Split.split(25_000, 90)).containsExactly(2_500, 22_500);
        assertThat(L44Split.split(15_000, 90)).containsExactly(1_500, 13_500);
        long[] odd = L44Split.split(10_001, 90);
        assertThat(odd).containsExactly(1_000, 9_001);
        assertThat(odd[0] + odd[1]).as("두 몫의 합 = 판매 금액").isEqualTo(10_001);
        assertThat(L44Split.split(10_000, 80)).containsExactly(2_000, 8_000);
    }
}
