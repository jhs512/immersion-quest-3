package com.back.mq;

import com.back.practice.L04DirectScore;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class S04Test {
    @Test
    void directScoreReplaysDataInit() {
        L04DirectScore app = new L04DirectScore();
        L04DirectScore.Author u1 = new L04DirectScore.Author("user1");
        L04DirectScore.Author u2 = new L04DirectScore.Author("user2");
        L04DirectScore.Author u3 = new L04DirectScore.Author("user3");

        app.writePost(u1);
        assertThat(u1.score).as("글 하나 = 3점").isEqualTo(3);
        app.writePost(u1);
        app.writePost(u1);
        app.writePost(u2);
        app.writePost(u2);
        app.writePost(u3);
        // PostDataInit의 댓글 1~8 작성자 순서
        for (L04DirectScore.Author a : new L04DirectScore.Author[]{u1, u2, u3, u2, u2, u3, u3, u1}) {
            app.writeComment(a);
        }
        assertThat(new int[]{u1.score, u2.score, u3.score}).as("초기 데이터와 같은 점수").containsExactly(11, 9, 6);
    }
}
