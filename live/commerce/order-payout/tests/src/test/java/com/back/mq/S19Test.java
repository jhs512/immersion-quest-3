package com.back.mq;

import com.back.boundedContext.post.domain.PostMember;
import com.back.practice.L19ReplicaFactory;
import com.back.shared.member.dto.MemberDto;
import org.junit.jupiter.api.Test;

import java.time.LocalDateTime;

import static org.assertj.core.api.Assertions.assertThat;

class S19Test {
    @Test
    void replicaIsCompleteFromStart() {
        LocalDateTime now = LocalDateTime.of(2026, 2, 3, 4, 5);
        PostMember copy = L19ReplicaFactory.create(new MemberDto(19, now, now, "t19", "별명19", 13));
        assertThat(copy.getId()).isEqualTo(19);
        assertThat(copy.getNickname()).as("만들 때부터 별명이 있어야 해요").isEqualTo("별명19");
        assertThat(copy.getActivityScore()).as("만들 때부터 점수가 있어야 해요").isEqualTo(13);
    }
}
