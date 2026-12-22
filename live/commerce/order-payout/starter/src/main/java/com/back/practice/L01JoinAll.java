package com.back.practice;

import com.back.boundedContext.member.app.MemberFacade;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;

// 01강. 여러 회원을 한 번에 가입시켜요.
// 중간에 한 명이 실패하면 앞에서 가입한 회원도 남지 않아야 해요.
@Service
@RequiredArgsConstructor
public class L01JoinAll {
    private final MemberFacade memberFacade;

    public void joinAll(List<String> usernames) {
        // TODO: usernames를 하나씩 돌며 memberFacade.join(username, "1234", username)을 부르세요.
        // TODO: 이 메서드 전체를 거래 하나로 묶으세요.
    }
}
