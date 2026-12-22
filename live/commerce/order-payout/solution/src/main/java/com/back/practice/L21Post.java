package com.back.practice;

import com.back.boundedContext.post.domain.PostMember;

// 21강. 글은 글 쪽 사본(PostMember)만 알아요. 회원 모듈 원본에 의존하지 않아요.
public class L21Post {
    private final PostMember author;
    private final String title;

    public L21Post(PostMember author, String title) {
        this.author = author;
        this.title = title;
    }

    public PostMember getAuthor() {
        return author;
    }

    public String getTitle() {
        return title;
    }
}
