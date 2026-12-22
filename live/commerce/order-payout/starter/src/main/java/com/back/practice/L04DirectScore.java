package com.back.practice;

// 04강. 글 쪽 코드가 회원 점수를 직접 더하는 "결합된" 버전이에요.
// 6강에서 알림 방식으로 바꾼 뒤에도 비교하려고 이 파일은 지우지 않아요.
public class L04DirectScore {
    public static class Author {
        public final String username;
        public int score;

        public Author(String username) {
            this.username = username;
        }
    }

    public void writePost(Author author) {
        // TODO: 글 하나를 쓰면 작성자 점수에 3점을 더하세요.
    }

    public void writeComment(Author author) {
        // TODO: 댓글 하나를 쓰면 작성자 점수에 1점을 더하세요.
    }
}
