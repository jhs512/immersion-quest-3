package com.back.practice;

import com.back.boundedContext.member.app.MemberFacade;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class L20ScoreService {
    private final MemberFacade memberFacade;

    // 20강. 원본만 고쳐요. increaseActivityScore가 수정 알림을 보내고,
    // 거래가 확정되면 사본들이 알림을 받아 따라와요.
    @Transactional
    public int addScore(String username, int amount) {
        return memberFacade.findByUsername(username).orElseThrow()
                .increaseActivityScore(amount);
    }
}
