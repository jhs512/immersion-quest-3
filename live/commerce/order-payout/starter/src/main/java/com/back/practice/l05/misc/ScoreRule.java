package com.back.practice.l05.misc;

// 05강. 점수 규칙이 "기타(misc)" 폴더에 섞여 있어요.
// 회원 업무 폴더(l05/member)로 옮기고 package 줄도 맞추세요.
public class ScoreRule {
    public static final int POST = 3;
    public static final int COMMENT = 1;

    public static int scoreOf(int posts, int comments) {
        return posts * POST + comments * COMMENT;
    }
}
