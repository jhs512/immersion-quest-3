package com.back.practice.l17;

// 17강. 지갑 쪽 회원 사본이에요. 아래 세 칸은 글 쪽 사본과 똑같아요.
// TODO: L17BaseMember를 상속하고 겹치는 세 칸은 지우세요. balance는 남겨요.
public class L17CashMember {
    private String username;
    private String nickname;
    private int activityScore;
    private long balance;

    public String getUsername() { return username; }
    public String getNickname() { return nickname; }
    public int getActivityScore() { return activityScore; }
    public long getBalance() { return balance; }
}
