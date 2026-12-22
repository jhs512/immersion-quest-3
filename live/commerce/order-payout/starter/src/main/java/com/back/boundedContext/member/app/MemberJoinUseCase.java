package com.back.boundedContext.member.app;

import com.back.boundedContext.member.domain.Member;
import com.back.boundedContext.member.out.MemberRepository;
import com.back.global.eventPublisher.EventPublisher;
import com.back.global.rsData.RsData;
import com.back.shared.member.event.MemberJoinedEvent;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class MemberJoinUseCase {
    private final MemberRepository memberRepository;
    private final EventPublisher eventPublisher;

    public RsData<Member> join(String username, String password, String nickname) {
        // 12강. 같은 username으로 두 번 가입하면 DB 제약 오류가 먼저 터져요.
        // TODO: 저장하기 전에 memberRepository.findByUsername(username)으로 확인하세요.
        // TODO: 이미 있으면 new DomainException("409-1", "이미 존재하는 username 입니다.")을 던지세요.

        Member member = memberRepository.save(new Member(username, password, nickname));

        eventPublisher.publish(new MemberJoinedEvent(member.toDto()));

        return new RsData<>("201-1", "%d번 회원이 생성되었습니다.".formatted(member.getId()), member);
    }
}
