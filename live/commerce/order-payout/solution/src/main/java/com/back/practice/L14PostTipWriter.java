package com.back.practice;

import com.back.boundedContext.post.app.PostFacade;
import com.back.boundedContext.post.domain.Post;
import com.back.boundedContext.post.domain.PostMember;
import com.back.shared.member.out.MemberApiClient;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

// 14강. 회원 모듈 내부 대신 요청 약속(MemberApiClient)만 알아요.
@Service
@RequiredArgsConstructor
public class L14PostTipWriter {
    private final PostFacade postFacade;
    private final MemberApiClient memberApiClient;

    public String write(String username, String title) {
        PostMember author = postFacade.findMemberByUsername(username).orElseThrow();
        Post post = postFacade.write(author, title, "내용").getData();
        // HTTP로 필요한 값(팁)만 받아요.
        return "%d번 글 · %s".formatted(post.getId(), memberApiClient.getRandomSecureTip());
    }
}
