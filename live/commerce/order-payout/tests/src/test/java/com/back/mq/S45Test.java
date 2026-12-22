package com.back.mq;

import com.back.practice.L45ReadyFilter;
import org.junit.jupiter.api.Test;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class S45Test {
    @Test
    void onlyWaitedCandidates() {
        LocalDate today = LocalDate.of(2026, 3, 15);
        List<LocalDateTime> dates = List.of(
                LocalDateTime.of(2026, 2, 28, 23, 59),
                LocalDateTime.of(2026, 3, 1, 0, 0),
                LocalDateTime.of(2026, 3, 10, 12, 0),
                LocalDateTime.of(2026, 1, 1, 9, 0)
        );
        assertThat(L45ReadyFilter.countReady(dates, today, 14)).as("3월 1일 0시보다 앞선 결제만").isEqualTo(2);
        assertThat(L45ReadyFilter.countReady(dates, today, 0)).isEqualTo(4);
        assertThat(L45ReadyFilter.countReady(dates, today, 100)).isZero();
    }
}
