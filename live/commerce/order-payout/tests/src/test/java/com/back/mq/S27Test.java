package com.back.mq;

import com.back.practice.L27PointSync;
import com.back.practice.point.L27PointMemberCreated;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.context.event.ApplicationEvents;
import org.springframework.test.context.event.RecordApplicationEvents;

import static org.assertj.core.api.Assertions.assertThat;

@RecordApplicationEvents
class S27Test extends MqSpringTest {
    @Autowired
    L27PointSync sync;
    @Autowired
    ApplicationEvents events;

    @Test
    void createdEventOnlyOnce() {
        sync.sync(27001, "t27", "첫별명");
        sync.sync(27001, "t27", "새별명");
        sync.sync(27002, "t27b", "다른사람");
        assertThat(count("select count(*) from PRACTICE_POINT_MEMBER where id = 27001")).isEqualTo(1);
        assertThat(jdbc.queryForObject("select nickname from PRACTICE_POINT_MEMBER where id = 27001", String.class))
                .as("수정은 반영").isEqualTo("새별명");
        assertThat(events.stream(L27PointMemberCreated.class).filter(e -> e.id() == 27001).count())
                .as("같은 회원의 생성 알림은 한 번만").isEqualTo(1);
        assertThat(events.stream(L27PointMemberCreated.class).filter(e -> e.id() == 27002).count()).isEqualTo(1);
    }
}
