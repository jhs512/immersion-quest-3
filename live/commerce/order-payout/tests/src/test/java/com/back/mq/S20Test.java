package com.back.mq;

import com.back.practice.L20ScoreService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import static org.assertj.core.api.Assertions.assertThat;

class S20Test extends MqSpringTest {
    @Autowired
    L20ScoreService service;

    @Test
    void replicasFollowScoreChange() {
        int id = join("t20");
        assertThat(service.addScore("t20", 7)).isEqualTo(7);
        assertThat(service.addScore("t20", 2)).isEqualTo(9);
        for (String table : new String[]{"MEMBER_MEMBER", "POST_MEMBER", "CASH_MEMBER", "MARKET_MEMBER", "PAYOUT_MEMBER"}) {
            assertThat(count("select activity_score from " + table + " where id = ?", id))
                    .as(table + "의 점수도 수정 알림으로 따라와요").isEqualTo(9);
        }
    }
}
