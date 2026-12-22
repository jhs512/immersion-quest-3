package com.back.practice;

import com.back.boundedContext.post.app.PostFacade;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

// 13강. 글을 쓴 응답에 보안 팁을 바로 넣어야 해요.
// 이 파일은 회원 모듈 구현(MemberFacade)을 직접 부르는 "결합된" 버전이에요.
// 14강에서 다른 파일로 개선해요. 비교하려고 이 파일은 지우지 않아요.
@Service
@RequiredArgsConstructor
public class L13PostTipWriter {
    private final PostFacade postFacade;

    public String write(String username, String title) {
        // TODO: MemberFacade를 final 필드로 받으세요.
        // TODO: postFacade.findMemberByUsername(username)으로 글 쪽 회원을 찾고 postFacade.write(회원, title, "내용")을 부르세요.
        // TODO: "%d번 글 · %s".formatted(글 번호, memberFacade.getRandomSecureTip())을 돌려주세요.
        return "";
    }
}
