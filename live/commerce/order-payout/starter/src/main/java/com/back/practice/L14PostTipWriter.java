package com.back.practice;

import com.back.boundedContext.post.app.PostFacade;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

// 14강. 13강과 같은 응답을 만들어요.
// 이번에는 회원 모듈 내부 코드를 모르고, 팁을 요청하는 약속(MemberApiClient)만 써요.
@Service
@RequiredArgsConstructor
public class L14PostTipWriter {
    private final PostFacade postFacade;

    public String write(String username, String title) {
        // TODO: com.back.shared.member.out.MemberApiClient를 final 필드로 받으세요.
        // TODO: 13강처럼 글을 쓰고 "%d번 글 · %s" 형식으로 돌려주세요. 팁은 memberApiClient에서 받아요.
        // 조심하세요: com.back.boundedContext.member 패키지의 클래스는 필드로 두지 않아요.
        return "";
    }
}
