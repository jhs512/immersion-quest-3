package com.back.mq;

import com.back.practice.L07MemberViews;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;

class S07Test extends MqSpringTest {
    @Autowired
    L07MemberViews l07;

    @Test
    void sameMemberInFiveTables() {
        Map<String, Integer> scores = l07.scoresOf(4);
        assertThat(scores.keySet()).as("다섯 표 모두").containsExactlyElementsOf(L07MemberViews.TABLES);
        Integer source = jdbc.queryForObject("select activity_score from MEMBER_MEMBER where id = 4", Integer.class);
        assertThat(scores.values()).as("4번 회원의 점수는 표마다 같아야 해요").allMatch(v -> v.equals(source));
        int id = join("t07");
        assertThat(l07.scoresOf(id)).as("새 회원도 다섯 표에 있어요").hasSize(5).containsValue(0);
    }
}
