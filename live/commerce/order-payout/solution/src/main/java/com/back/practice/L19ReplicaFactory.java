package com.back.practice;

import com.back.boundedContext.post.domain.PostMember;
import com.back.shared.member.dto.MemberDto;

public class L19ReplicaFactory {
    // 19강. 만들 때 필요한 값을 모두 받아요. 비어 있는 순간이 없어요.
    public static PostMember create(MemberDto member) {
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
