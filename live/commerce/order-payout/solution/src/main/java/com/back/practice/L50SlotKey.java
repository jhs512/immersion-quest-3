package com.back.practice;

import java.time.Clock;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.time.temporal.ChronoUnit;

public class L50SlotKey {
    // 50강. 시 단위로 잘라야 같은 회차의 호출이 같은 키를 받아요.
    // 같은 키로 다시 실행하면 Spring Batch가 이미 끝난 작업으로 보고 막아 줘요.
    public static String slotKey(Clock clock) {
        return LocalDateTime.now(clock)
                .truncatedTo(ChronoUnit.HOURS)
                .format(DateTimeFormatter.ISO_LOCAL_DATE_TIME);
    }
}
