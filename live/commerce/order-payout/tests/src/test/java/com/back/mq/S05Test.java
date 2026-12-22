package com.back.mq;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class S05Test {
    @Test
    void scoreRuleMovedToMemberFolder() throws Exception {
        Class<?> moved = Class.forName("com.back.practice.l05.member.ScoreRule");
        int score = (int) moved.getMethod("scoreOf", int.class, int.class).invoke(null, 3, 2);
        assertThat(score).as("옮긴 뒤에도 규칙은 그대로").isEqualTo(11);
        assertThatThrownBy(() -> Class.forName("com.back.practice.l05.misc.ScoreRule"))
                .as("misc 폴더의 옛 파일은 지워야 해요").isInstanceOf(ClassNotFoundException.class);
    }
}
