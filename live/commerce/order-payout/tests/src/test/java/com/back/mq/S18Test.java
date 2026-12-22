package com.back.mq;

import com.back.practice.L18JoinCounter;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import static org.assertj.core.api.Assertions.assertThat;

class S18Test extends MqSpringTest {
    @Autowired
    L18JoinCounter counter;

    @Test
    void recordsOnlyCommittedJoins() {
        join("t18");
        assertThat(counter.usernames()).as("확정된 가입은 기록").contains("t18");

        tx().executeWithoutResult(status -> {
            join("t18r");
            status.setRollbackOnly();
        });
        assertThat(count("select count(*) from MEMBER_MEMBER where username = 't18r'")).isZero();
        assertThat(counter.usernames()).as("취소된 가입은 기록하면 안 돼요(AFTER_COMMIT)").doesNotContain("t18r");
    }
}
