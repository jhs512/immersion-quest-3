package com.back.practice;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;

public class L45ReadyFilter {
    // 45강. 기준 시각은 날짜의 0시예요. 같은 시각은 아직 준비 전이에요(isBefore).
    public static long countReady(List<LocalDateTime> paymentDates, LocalDate today, int waitingDays) {
        LocalDateTime cutoff = today.minusDays(waitingDays).atStartOfDay();
        return paymentDates.stream().filter(date -> date.isBefore(cutoff)).count();
    }
}
