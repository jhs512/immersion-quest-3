package com.back.practice;

import com.back.boundedContext.member.domain.Member;

// 21강. 글이 회원 모듈의 원본 Member를 직접 들고 있어요.
// TODO: 작성자 타입을 글 쪽 사본 PostMember로 바꾸세요. 필드, 생성자, getter 모두요.
public class L21Post {
    private final Member author;
    private final String title;

    public L21Post(Member author, String title) {
        this.author = author;
        this.title = title;
    }

    public Member getAuthor() {
        return author;
    }

    public String getTitle() {
        return title;
    }
}
