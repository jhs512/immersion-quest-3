package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;

// 07강. 같은 회원이 업무마다 다른 표에 있어요. 표마다 활동 점수를 읽어 모아요.
@Service
@RequiredArgsConstructor
public class L07MemberViews {
    public static final List<String> TABLES = List.of(
            "MEMBER_MEMBER", "POST_MEMBER", "CASH_MEMBER", "MARKET_MEMBER", "PAYOUT_MEMBER"
    );

    private final JdbcTemplate jdbc;

    public Map<String, Integer> scoresOf(int memberId) {
        // TODO: TABLES의 표마다 "select activity_score from 표 where id = ?"를 실행하세요.
        // TODO: 표 이름 → 점수를 LinkedHashMap에 담아 돌려주세요.
        return Map.of();
    }
}
