package com.back.practice;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;

// 45강. 결제 뒤 일정 기간을 기다린 정산 후보만 모아요.
// 기준 시각은 (오늘 - waitingDays)일의 0시이고, 그보다 "앞선" 결제만 준비된 후보예요.
public class L45ReadyFilter {
    public static long countReady(List<LocalDateTime> paymentDates, LocalDate today, int waitingDays) {
        // TODO: 기준 시각 = today.minusDays(waitingDays).atStartOfDay()
        // TODO: 기준 시각보다 앞선(isBefore) 결제만 세세요.
        return paymentDates.size();
    }
}
