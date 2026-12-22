package com.back.mq;

import com.back.practice.L13PostTipWriter;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import static org.assertj.core.api.Assertions.assertThat;

class S13Test extends MqSpringTest {
    @Autowired
    L13PostTipWriter writer;

    @Test
    void directTipWorks() {
        int id = join("t13");
        String result = writer.write("t13", "팁글13");
        Integer postId = jdbc.queryForObject("select max(id) from POST_POST where author_id = ?", Integer.class, id);
        assertThat(postId).as("글이 저장돼야 해요").isNotNull();
        assertThat(result).isEqualTo("%d번 글 · %s".formatted(postId, memberFacade.getRandomSecureTip()));
    }
}
