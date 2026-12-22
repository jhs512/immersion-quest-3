package com.back.practice;

import com.back.boundedContext.member.app.MemberFacade;
import com.back.boundedContext.post.app.PostFacade;
import com.back.boundedContext.post.domain.Post;
import com.back.boundedContext.post.domain.PostMember;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

// 13강. 결합된 버전. 글 쪽이 회원 모듈 구현(MemberFacade)을 직접 알아요.
@Service
@RequiredArgsConstructor
public class L13PostTipWriter {
    private final PostFacade postFacade;
    private final MemberFacade memberFacade;

    public String write(String username, String title) {
        PostMember author = postFacade.findMemberByUsername(username).orElseThrow();
        Post post = postFacade.write(author, title, "내용").getData();
        return "%d번 글 · %s".formatted(post.getId(), memberFacade.getRandomSecureTip());
    }
}
