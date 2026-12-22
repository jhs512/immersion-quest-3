package com.back.practice;

import org.springframework.stereotype.Component;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

// 06강. 회원 쪽 점수판이에요. 글 하나에 몇 점을 줄지는 여기서만 정해요.
@Component
public class L06ScoreBoard {
    private final Map<Integer, Integer> scores = new ConcurrentHashMap<>();
    private final int pointsPerPost = 5;

    // TODO: 이 메서드가 L06Writer.Written 알림을 받도록 어노테이션을 붙이세요.
    public void handle(L06Writer.Written event) {
        scores.merge(event.authorId(), pointsPerPost, Integer::sum);
    }

    public int scoreOf(int authorId) {
        return scores.getOrDefault(authorId, 0);
    }
}
