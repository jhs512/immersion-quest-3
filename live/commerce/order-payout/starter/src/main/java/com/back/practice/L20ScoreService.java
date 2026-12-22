package com.back.practice;

import com.back.boundedContext.member.app.MemberFacade;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

// 20강. 원본 회원의 점수를 올려요. 다른 업무의 사본은 수정 알림을 받아 따라와요.
@Service
@RequiredArgsConstructor
public class L20ScoreService {
    private final MemberFacade memberFacade;

    @Transactional
    public int addScore(String username, int amount) {
        // TODO: memberFacade.findByUsername(username)으로 회원을 찾으세요.
        // TODO: member.increaseActivityScore(amount)의 결과를 돌려주세요.
        return 0;
    }
}
