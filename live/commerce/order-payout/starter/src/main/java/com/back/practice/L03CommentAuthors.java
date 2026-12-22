package com.back.practice;

import com.back.boundedContext.post.app.PostFacade;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

// 03강. 댓글은 글에 달려 있어요. 글 하나의 댓글 작성자를 달린 순서대로 모아요.
@Service
@RequiredArgsConstructor
public class L03CommentAuthors {
    private final PostFacade postFacade;

    @Transactional(readOnly = true)
    public List<String> authorsOf(int postId) {
        // TODO: postFacade.findById(postId)로 글을 찾고 getComments()의 작성자 username을 모으세요.
        return List.of();
    }
}
