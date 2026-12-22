package com.back.practice;

import com.back.boundedContext.member.app.MemberFacade;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

// 01강. 여러 회원을 한 번에 가입시켜요.
@Service
@RequiredArgsConstructor
public class L01JoinAll {
    private final MemberFacade memberFacade;

    // 바깥 거래 하나에 모든 가입이 참여해요.
    // 중간에 예외가 나면 앞의 가입까지 함께 취소(rollback)돼요.
    @Transactional
    public void joinAll(List<String> usernames) {
        for (String username : usernames) {
            memberFacade.join(username, "1234", username);
        }
    }
}
