package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

// 25강. 지갑 잔액과 거래 내역(CASH_CASH_LOG)을 대조해요.
@Service
@RequiredArgsConstructor
public class L25Ledger {
    private final JdbcTemplate jdbc;

    // 한 사람의 내역 amount를 모두 더해요. 출금은 음수로 기록돼 있어요.
    public long sumOfLogs(String username) {
        // TODO: CASH_CASH_LOG(l)와 CASH_MEMBER(m)를 l.holder_id = m.id로 잇고 coalesce(sum(l.amount), 0)을 읽으세요.
        return 0;
    }

    // 한 사람의 무통장 입금(event_type = '충전__무통장입금') 건수를 세요.
    public long depositCount(String username) {
        // TODO
        return 0;
    }
}
