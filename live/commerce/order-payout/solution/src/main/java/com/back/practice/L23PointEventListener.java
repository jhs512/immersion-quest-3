package com.back.practice;

import com.back.practice.point.L23PointMember;
import com.back.practice.point.L23PointMemberRepository;
import com.back.shared.member.dto.MemberDto;
import com.back.shared.member.event.MemberJoinedEvent;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.event.TransactionalEventListener;

import static org.springframework.transaction.annotation.Propagation.REQUIRES_NEW;
import static org.springframework.transaction.event.TransactionPhase.AFTER_COMMIT;

@Component
@RequiredArgsConstructor
public class L23PointEventListener {
    private final L23PointMemberRepository repository;

    // 23강. 기존 가입 알림을 재사용해요. 가입이 확정된 뒤 새 거래에서 사본을 저장해요.
    @TransactionalEventListener(phase = AFTER_COMMIT)
    @Transactional(propagation = REQUIRES_NEW)
    public void handle(MemberJoinedEvent event) {
        MemberDto member = event.getMember();
        repository.save(new L23PointMember(member.getId(), member.getUsername(), member.getNickname()));
    }
}
