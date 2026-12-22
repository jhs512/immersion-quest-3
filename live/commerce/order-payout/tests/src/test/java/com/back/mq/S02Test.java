package com.back.mq;

import com.back.practice.L02PostCount;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import static org.assertj.core.api.Assertions.assertThat;

class S02Test extends MqSpringTest {
    @Autowired
    L02PostCount l02;

    @Test
    void countsPostsPerAuthor() {
        for (String username : new String[]{"user1", "user2", "user3", "admin"}) {
            long truth = count("select count(*) from POST_POST p join POST_MEMBER m on p.author_id = m.id where m.username = ?", username);
            assertThat(l02.countByUsername(username)).as(username + "의 글 수(H2 기준)").isEqualTo(truth);
        }
        assertThat(l02.countByUsername("user1")).as("user1과 user2의 글 수는 달라요").isNotEqualTo(l02.countByUsername("user2"));
    }
}
