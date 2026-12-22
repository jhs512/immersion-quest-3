package com.back.practice;

import com.back.practice.point.L23PointMemberRepository;
import com.back.shared.member.event.MemberJoinedEvent;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

// 23강. 포인트 업무에도 회원이 필요해요.
// 새 알림을 만들지 않고, 이미 있는 가입 알림(MemberJoinedEvent)을 다시 받아 써요.
@Component
@RequiredArgsConstructor
public class L23PointEventListener {
    private final L23PointMemberRepository repository;

    // TODO: 가입 거래가 확정된 뒤 새 거래(REQUIRES_NEW)에서 실행되도록 어노테이션 두 개를 붙이세요.
    public void handle(MemberJoinedEvent event) {
        // TODO: event.getMember()의 id, username, nickname으로 L23PointMember를 만들어 저장하세요.
    }
}
