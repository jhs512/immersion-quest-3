package com.back.mq;

import com.back.practice.L13PostTipWriter;
import com.back.practice.L14PostTipWriter;
import com.back.shared.member.out.MemberApiClient;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import static org.assertj.core.api.Assertions.assertThat;

class S14Test extends MqSpringTest {
    @Autowired
    L14PostTipWriter writer;

    @Test
    void tipThroughApiClient() {
        assertThat(hasFieldFromPackage(L14PostTipWriter.class, "com.back.boundedContext.member"))
                .as("14강 파일은 회원 모듈 내부 클래스를 필드로 두지 않아요").isFalse();
        assertThat(hasFieldOfType(L14PostTipWriter.class, MemberApiClient.class)).as("MemberApiClient 필드").isTrue();
        assertThat(L13PostTipWriter.class).as("13강의 결합된 버전은 비교용으로 남아 있어야 해요").isNotNull();

        int id = join("t14");
        String result = writer.write("t14", "팁글14");
        Integer postId = jdbc.queryForObject("select max(id) from POST_POST where author_id = ?", Integer.class, id);
        assertThat(postId).isNotNull();
        assertThat(result).isEqualTo("%d번 글 · %s".formatted(postId, memberFacade.getRandomSecureTip()));
    }
}
