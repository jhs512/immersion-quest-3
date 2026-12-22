package com.back.practice;

import com.back.boundedContext.post.domain.PostMember;
import com.back.shared.member.dto.MemberDto;

import java.time.LocalDateTime;

// 16강. 글 쪽 회원 사본은 원본의 번호와 날짜를 그대로 지켜야 해요.
public class L16Replica {
    public static PostMember copyOf(MemberDto member) {
        // TODO: 새 번호 0과 지금 시각 대신 원본의 id, createDate, modifyDate를 쓰세요.
        return new PostMember(
                0,
                LocalDateTime.now(),
                LocalDateTime.now(),
                member.getUsername(),
                "",
                member.getNickname(),
                member.getActivityScore()
        );
    }
}
