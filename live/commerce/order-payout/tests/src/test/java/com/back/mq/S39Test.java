package com.back.mq;

import com.back.practice.l39.L39Post;
import com.back.practice.l39.L39PostDto;
import org.junit.jupiter.api.Test;

import java.lang.reflect.Method;
import java.util.Arrays;

import static org.assertj.core.api.Assertions.assertThat;

class S39Test {
    @Test
    void conversionMovedToDomain() throws Exception {
        boolean sharedKnowsDomain = Arrays.stream(L39PostDto.class.getDeclaredMethods())
                .map(Method::getParameterTypes).flatMap(Arrays::stream).anyMatch(t -> t == L39Post.class);
        assertThat(sharedKnowsDomain).as("공유 DTO는 L39Post를 몰라야 해요").isFalse();
        Method toDto = L39Post.class.getMethod("toDto");
        assertThat(toDto.getReturnType()).isEqualTo(L39PostDto.class);
        L39PostDto dto = (L39PostDto) toDto.invoke(new L39Post(7, "제목7"));
        assertThat(dto.id()).isEqualTo(7);
        assertThat(dto.title()).isEqualTo("제목7");
    }
}
