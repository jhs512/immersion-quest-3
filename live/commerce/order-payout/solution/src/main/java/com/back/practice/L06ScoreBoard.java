package com.back.practice;

import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Component;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

@Component
public class L06ScoreBoard {
    private final Map<Integer, Integer> scores = new ConcurrentHashMap<>();
    private final int pointsPerPost = 5;

    // 알림을 받는 쪽이 점수 규칙을 가져요.
    @EventListener
    public void handle(L06Writer.Written event) {
        scores.merge(event.authorId(), pointsPerPost, Integer::sum);
    }

    public int scoreOf(int authorId) {
        return scores.getOrDefault(authorId, 0);
    }
}
