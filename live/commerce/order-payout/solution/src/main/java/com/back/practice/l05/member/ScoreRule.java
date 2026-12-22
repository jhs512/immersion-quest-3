package com.back.practice.l05.member;

// 05강. 점수 규칙을 회원 업무 폴더로 옮겼어요. package 줄도 폴더와 같아요.
public class ScoreRule {
    public static final int POST = 3;
    public static final int COMMENT = 1;

    public static int scoreOf(int posts, int comments) {
        return posts * POST + comments * COMMENT;
    }
}
