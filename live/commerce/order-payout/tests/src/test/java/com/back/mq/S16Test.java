package com.back.mq;

import com.back.boundedContext.post.domain.PostMember;
import com.back.practice.L16Replica;
import com.back.shared.member.dto.MemberDto;
import org.junit.jupiter.api.Test;

import java.time.LocalDateTime;

import static org.assertj.core.api.Assertions.assertThat;

class S16Test {
    @Test
    void copyKeepsIdAndDates() {
        LocalDateTime created = LocalDateTime.of(2026, 1, 1, 10, 0);
        LocalDateTime modified = LocalDateTime.of(2026, 1, 2, 9, 30);
        MemberDto source = new MemberDto(42, created, modified, "t16", "별명16", 7);
        PostMember copy = L16Replica.copyOf(source);
        assertThat(copy.getId()).as("원본 번호").isEqualTo(42);
        assertThat(copy.getCreateDate()).as("원본 생성 시각").isEqualTo(created);
        assertThat(copy.getModifyDate()).as("원본 수정 시각").isEqualTo(modified);
        assertThat(copy.getUsername()).isEqualTo("t16");
    }
}
