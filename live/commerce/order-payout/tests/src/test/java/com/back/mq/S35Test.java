package com.back.mq;

import com.back.practice.L35AdminPayment;
import com.back.shared.market.dto.OrderDto;
import com.back.shared.market.event.MarketOrderPaymentRequestedEvent;
import org.junit.jupiter.api.Test;

import java.time.LocalDateTime;

import static org.assertj.core.api.Assertions.assertThat;

class S35Test {
    static MarketOrderPaymentRequestedEvent request(long salePrice, long pg) {
        LocalDateTime now = LocalDateTime.now();
        return new MarketOrderPaymentRequestedEvent(
                new OrderDto(1, now, now, 4, "유저1", salePrice, salePrice, now, null), pg);
    }

    @Test
    void shortfallNeedsWholeEvent() {
        L35AdminPayment admin = new L35AdminPayment();
        assertThat(admin.shortfall(request(25_000, 5_000), 3_000)).isEqualTo(17_000);
        assertThat(admin.shortfall(request(25_000, 5_000), 19_000)).isEqualTo(1_000);
        assertThat(admin.shortfall(request(25_000, 5_000), 20_000)).isZero();
        assertThat(admin.shortfall(request(25_000, 5_000), 90_000)).as("남아도 음수가 아니라 0").isZero();
    }
}
