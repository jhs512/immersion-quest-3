package com.back.mq;

import com.back.practice.L06ScoreBoard;
import com.back.practice.L06Writer;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import static org.assertj.core.api.Assertions.assertThat;

class S06Test extends MqSpringTest {
    @Autowired
    L06Writer writer;
    @Autowired
    L06ScoreBoard board;

    @Test
    void writerOnlyNotifies() {
        assertThat(hasFieldOfType(L06Writer.class, L06ScoreBoard.class))
                .as("글 쪽(L06Writer)은 점수판을 직접 들고 있지 않아야 해요").isFalse();
        int before = board.scoreOf(60601);
        writer.write(60601);
        writer.write(60601);
        assertThat(board.scoreOf(60601) - before).as("알림 두 번이면 점수판 기준 5점씩 두 번").isEqualTo(10);
        assertThat(board.scoreOf(60602)).as("다른 작성자 점수는 그대로").isZero();
    }
}
