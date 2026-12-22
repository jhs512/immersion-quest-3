package com.back.practice;

import com.back.boundedContext.post.app.PostFacade;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
@RequiredArgsConstructor
public class L03CommentAuthors {
    private final PostFacade postFacade;

    @Transactional(readOnly = true)
    public List<String> authorsOf(int postId) {
        // 댓글 목록은 글(Post)이 들고 있어요. 달린 순서대로 작성자 이름을 꺼내요.
        return postFacade.findById(postId).orElseThrow()
                .getComments().stream()
                .map(comment -> comment.getAuthor().getUsername())
                .toList();
    }
}
