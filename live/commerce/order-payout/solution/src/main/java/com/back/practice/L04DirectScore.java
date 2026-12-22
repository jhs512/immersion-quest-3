package com.back.practice;

// 04강. 글 쪽 코드가 회원 점수를 직접 더하는 "결합된" 버전이에요.
public class L04DirectScore {
    public static class Author {
        public final String username;
        public int score;

        public Author(String username) {
            this.username = username;
        }
    }

    // 글 쪽이 회원 규칙(3점)을 알고 있어요. 규칙이 바뀌면 이 파일도 고쳐야 해요.
    public void writePost(Author author) {
        author.score += 3;
    }

    public void writeComment(Author author) {
        author.score += 1;
    }
}
