package com.back.mq;

import com.back.practice.L03CommentAuthors;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class S03Test extends MqSpringTest {
    @Autowired
    L03CommentAuthors l03;

    @Test
    void commentAuthorsInOrder() {
        for (int postId : new int[]{1, 2, 3, 4}) {
            List<String> truth = jdbc.queryForList(
                    "select m.username from POST_POST_COMMENT c join POST_MEMBER m on c.author_id = m.id where c.post_id = ? order by c.id",
                    String.class, postId);
            assertThat(truth).isNotEmpty();
            assertThat(l03.authorsOf(postId)).as(postId + "번 글의 댓글 작성자(달린 순서)").containsExactlyElementsOf(truth);
        }
    }
}
