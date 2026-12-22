package com.back.mq;

import com.back.practice.L22Runners;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class S22Test extends MqSpringTest {
    @Test
    void membersBeforePosts() {
        assertThat(L22Runners.LOG).contains("members", "posts");
        assertThat(L22Runners.LOG.indexOf("members")).as("앱을 켤 때 회원 준비가 먼저").isLessThan(L22Runners.LOG.indexOf("posts"));
    }
}
