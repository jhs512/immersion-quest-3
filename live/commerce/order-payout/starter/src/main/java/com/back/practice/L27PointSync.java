package com.back.practice;

import com.back.global.eventPublisher.EventPublisher;
import com.back.practice.point.L23PointMember;
import com.back.practice.point.L23PointMemberRepository;
import com.back.practice.point.L27PointMemberCreated;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

// 27강. 가입과 수정 알림이 모두 이 메서드로 와요.
// 사본은 저장하거나 고치되, "처음 생겼다" 알림은 새 회원일 때만 보내야 해요.
@Service
@RequiredArgsConstructor
public class L27PointSync {
    private final L23PointMemberRepository repository;
    private final EventPublisher eventPublisher;

    @Transactional
    public L23PointMember sync(int id, String username, String nickname) {
        // TODO: 저장하기 전에 repository.existsById(id)로 새 회원인지 확인하세요.
        L23PointMember saved = repository.save(new L23PointMember(id, username, nickname));

        // 조심하세요: 지금은 수정할 때도 생성 알림을 보내요.
        eventPublisher.publish(new L27PointMemberCreated(id));

        return saved;
    }
}
