package com.back.practice;

import com.back.global.eventPublisher.EventPublisher;
import com.back.practice.point.L23PointMember;
import com.back.practice.point.L23PointMemberRepository;
import com.back.practice.point.L27PointMemberCreated;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class L27PointSync {
    private final L23PointMemberRepository repository;
    private final EventPublisher eventPublisher;

    @Transactional
    public L23PointMember sync(int id, String username, String nickname) {
        // 27강. 저장하기 전에 새 회원인지 먼저 확인해요. 저장한 뒤에는 늘 "있음"이에요.
        boolean isNew = !repository.existsById(id);

        L23PointMember saved = repository.save(new L23PointMember(id, username, nickname));

        // 수정일 때는 생성 알림을 보내지 않아요. 지갑 같은 후속 작업이 두 번 생기지 않게요.
        if (isNew) {
            eventPublisher.publish(new L27PointMemberCreated(id));
        }

        return saved;
    }
}
