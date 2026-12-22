package com.back.mq;

import com.back.boundedContext.member.domain.Member;
import com.back.boundedContext.post.domain.PostMember;
import com.back.practice.L21Post;
import org.junit.jupiter.api.Test;

import java.lang.reflect.Constructor;
import java.lang.reflect.Method;
import java.util.Arrays;

import static org.assertj.core.api.Assertions.assertThat;

class S21Test {
    @Test
    void authorIsPostSideReplica() throws Exception {
        assertThat(L21Post.class.getDeclaredField("author").getType()).isEqualTo(PostMember.class);
        assertThat(L21Post.class.getMethod("getAuthor").getReturnType()).isEqualTo(PostMember.class);
        boolean usesMember = Arrays.stream(L21Post.class.getDeclaredConstructors())
                .map(Constructor::getParameterTypes).flatMap(Arrays::stream).anyMatch(t -> t == Member.class)
                || Arrays.stream(L21Post.class.getDeclaredMethods())
                .map(Method::getParameterTypes).flatMap(Arrays::stream).anyMatch(t -> t == Member.class);
        assertThat(usesMember).as("원본 Member 의존이 남아 있으면 안 돼요").isFalse();
    }
}
