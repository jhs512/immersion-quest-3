package com.back.practice;

import com.back.boundedContext.post.domain.PostMember;
import com.back.shared.member.dto.MemberDto;

// 19강. 사본을 만들 때 별명과 점수가 비어 있으면 다음 알림이 올 때까지 틀린 값을 보여 줘요.
public class L19ReplicaFactory {
    public static PostMember create(MemberDto member) {
        // TODO: null과 0 대신 원본의 nickname과 activityScore를 넣으세요.
        return new PostMember(
                member.getId(),
                member.getCreateDate(),
                member.getModifyDate(),
                member.getUsername(),
                "",
                null,
                0
        );
    }
}
