package com.back.mq;

import com.back.practice.L31PostTitles;
import com.back.shared.post.out.PostApiClient;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class S31Test extends MqSpringTest {
    @Autowired
    L31PostTitles l31;

    @Test
    void titlesOverHttp() {
        assertThat(hasFieldFromPackage(L31PostTitles.class, "com.back.boundedContext.post")).as("글 모듈 내부를 모르게").isFalse();
        assertThat(hasFieldOfType(L31PostTitles.class, PostApiClient.class)).isTrue();
        List<String> truth = jdbc.queryForList("select title from POST_POST", String.class);
        assertThat(l31.titles()).isNotEmpty().containsExactlyInAnyOrderElementsOf(truth);
    }
}
