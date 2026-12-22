package com.back.practice;

import com.back.boundedContext.post.domain.PostMember;
import com.back.shared.member.dto.MemberDto;

public class L16Replica {
    // 16강. 사본은 번호를 새로 만들지 않아요. 원본의 번호와 날짜를 그대로 써야 다른 모듈과 연결돼요.
    public static PostMember copyOf(MemberDto member) {
        return new PostMember(
                member.getId(),
                member.getCreateDate(),
                member.getModifyDate(),
                member.getUsername(),
                "",
                member.getNickname(),
                member.getActivityScore()
        );
    }
}
