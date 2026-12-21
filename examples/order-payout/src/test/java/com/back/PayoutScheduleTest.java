package com.back;

import com.back.boundedContext.payout.in.PayoutScheduler;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.batch.core.job.Job;
import org.springframework.batch.core.job.parameters.JobParameters;
import org.springframework.batch.core.launch.JobOperator;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.scheduling.support.CronExpression;

import java.time.Clock;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.ZonedDateTime;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;

class PayoutScheduleTest {
    @Test
    void 서울_시계에서_세_회차를_나누고_같은_회차는_같은_키를_써요() throws Exception {
        // 실제 예약을 등록하지 않고 정해진 시각을 차례로 주입해요.
        ZoneId seoul = ZoneId.of("Asia/Seoul");
        ZonedDateTime day = LocalDate.of(2026, 1, 2).atStartOfDay(seoul);
        Job job = mock(Job.class);
        JobOperator operator = mock(JobOperator.class);
        for (String hour : new String[]{"01", "04", "22"}) {
            var entry = PayoutScheduler.class.getMethod("runAt" + hour);
            Scheduled schedule = entry.getAnnotation(Scheduled.class);
            assertThat(schedule.zone()).isEqualTo("Asia/Seoul");
            var next = CronExpression.parse(schedule.cron()).next(day);
            assertThat(next).isEqualTo(day.plusHours(Integer.parseInt(hour)));
            entry.invoke(new PayoutScheduler(Clock.fixed(next.toInstant(), seoul), operator, job));
        }
        // 같은 회차에서 호출 시각이 몇 초 늦어져도 새 작업으로 보지 않아요.
        var late = day.plusHours(22).plusSeconds(5);
        new PayoutScheduler(Clock.fixed(late.toInstant(), seoul), operator, job).runAt22();
        var parameters = ArgumentCaptor.forClass(JobParameters.class);
        verify(operator, times(4)).start(same(job), parameters.capture());
        assertThat(parameters.getAllValues()).extracting(p -> p.getString("runDateTime"))
                .containsExactly("2026-01-02T01:00:00", "2026-01-02T04:00:00",
                        "2026-01-02T22:00:00", "2026-01-02T22:00:00");
    }
}
