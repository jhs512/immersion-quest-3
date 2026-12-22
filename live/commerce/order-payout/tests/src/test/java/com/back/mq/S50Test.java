package com.back.mq;

import com.back.practice.L50SlotKey;
import org.junit.jupiter.api.Test;

import java.time.Clock;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.ZonedDateTime;

import static org.assertj.core.api.Assertions.assertThat;

class S50Test {
    static Clock at(ZonedDateTime time) {
        return Clock.fixed(time.toInstant(), time.getZone());
    }

    @Test
    void slotKeyPerHour() {
        ZonedDateTime day = LocalDate.of(2026, 1, 2).atStartOfDay(ZoneId.of("Asia/Seoul"));
        assertThat(L50SlotKey.slotKey(at(day.plusHours(1)))).isEqualTo("2026-01-02T01:00:00");
        assertThat(L50SlotKey.slotKey(at(day.plusHours(4)))).isEqualTo("2026-01-02T04:00:00");
        assertThat(L50SlotKey.slotKey(at(day.plusHours(22)))).isEqualTo("2026-01-02T22:00:00");
        assertThat(L50SlotKey.slotKey(at(day.plusHours(22).plusSeconds(5)))).as("몇 초 늦어도 같은 회차").isEqualTo("2026-01-02T22:00:00");
        assertThat(L50SlotKey.slotKey(at(day.plusHours(22).plusMinutes(59)))).isEqualTo("2026-01-02T22:00:00");
    }
}
