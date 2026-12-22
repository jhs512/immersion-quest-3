package com.back.mq;

import com.back.global.exception.DomainException;
import com.back.practice.L28PostBatch;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class S28Test extends MqSpringTest {
    @Autowired
    L28PostBatch batch;

    @Test
    void allOrNothing() {
        int id = join("t28");
        assertThatThrownBy(() -> batch.writeAll("t28", List.of("가", " ", "다")))
                .isInstanceOfSatisfying(DomainException.class, e -> assertThat(e.getResultCode()).isEqualTo("400-1"));
        assertThat(count("select count(*) from POST_POST where author_id = ?", id)).as("실패하면 앞의 글도 취소").isZero();
        assertThat(count("select activity_score from MEMBER_MEMBER where id = ?", id)).as("취소된 글은 점수도 없음").isZero();

        assertThat(batch.writeAll("t28", List.of("가", "나"))).isEqualTo(2);
        assertThat(count("select count(*) from POST_POST where author_id = ?", id)).isEqualTo(2);
        assertThat(count("select activity_score from MEMBER_MEMBER where id = ?", id)).as("확정 뒤 3점씩").isEqualTo(6);
    }
}
