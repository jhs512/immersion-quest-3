package com.back.practice;

import com.back.boundedContext.post.app.PostFacade;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class L02PostCount {
    private final PostFacade postFacade;

    @Transactional(readOnly = true)
    public long countByUsername(String username) {
        // 글마다 작성자(PostMember)가 붙어 있어요. 작성자 username으로 걸러 세요.
        return postFacade.findByOrderByIdDesc().stream()
                .filter(post -> post.getAuthor().getUsername().equals(username))
                .count();
    }
}
