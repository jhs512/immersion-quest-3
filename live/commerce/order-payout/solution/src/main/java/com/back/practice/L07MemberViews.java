package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
@RequiredArgsConstructor
public class L07MemberViews {
    public static final List<String> TABLES = List.of(
            "MEMBER_MEMBER", "POST_MEMBER", "CASH_MEMBER", "MARKET_MEMBER", "PAYOUT_MEMBER"
    );

    private final JdbcTemplate jdbc;

    public Map<String, Integer> scoresOf(int memberId) {
        // 표 순서를 지키려고 LinkedHashMap을 써요.
        Map<String, Integer> scores = new LinkedHashMap<>();
        for (String table : TABLES) {
            Integer score = jdbc.queryForObject(
                    "select activity_score from " + table + " where id = ?", Integer.class, memberId);
            scores.put(table, score);
        }
        return scores;
    }
}
