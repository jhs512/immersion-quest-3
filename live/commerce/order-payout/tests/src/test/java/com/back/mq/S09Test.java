package com.back.mq;

import com.back.boundedContext.post.app.PostFacade;
import com.back.boundedContext.post.domain.Post;
import com.back.global.exception.DomainException;
import com.back.global.rsData.RsData;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class S09Test extends MqSpringTest {
    @Autowired
    PostFacade postFacade;

    @Test
    void writeByUsernameSavesAndNotifies() {
        int id = join("t09");
        RsData<Post> rs = postFacade.writeByUsername("t09", "제목t09", "내용");
        assertThat(rs).as("RsData를 돌려줘야 해요").isNotNull();
        assertThat(rs.getResultCode()).isEqualTo("201-1");
        assertThat(count("select count(*) from POST_POST where author_id = ?", id)).as("POST_POST에 저장").isEqualTo(1);
        assertThat(count("select activity_score from MEMBER_MEMBER where id = ?", id))
                .as("거래가 확정되면 작성 알림으로 원본 회원 점수가 3점 올라요").isEqualTo(3);
        assertThatThrownBy(() -> postFacade.writeByUsername("t09-nobody", "x", "y"))
                .isInstanceOfSatisfying(DomainException.class, e -> assertThat(e.getResultCode()).isEqualTo("404-1"));
    }
}
