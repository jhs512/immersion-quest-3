package com.back.practice;

import java.time.Clock;
import java.time.LocalDateTime;

// 50강. 하루 세 번(01시, 04시, 22시) 배치를 돌려요.
// 회차마다 실행 키가 달라야 하고, 같은 회차에서 몇 초 늦게 불려도 같은 키여야 해요.
public class L50SlotKey {
    public static String slotKey(Clock clock) {
        // TODO: 시(hour) 단위로 자르고(truncatedTo(ChronoUnit.HOURS))
        //       DateTimeFormatter.ISO_LOCAL_DATE_TIME으로 바꾸세요.
        return LocalDateTime.now(clock).toString();
    }
}
