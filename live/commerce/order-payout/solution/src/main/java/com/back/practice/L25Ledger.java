package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class L25Ledger {
    private final JdbcTemplate jdbc;

    // 25강. 입금은 양수, 출금은 음수로 남아요. 모두 더하면 잔액이 돼야 해요.
    public long sumOfLogs(String username) {
        Long sum = jdbc.queryForObject(
                "select coalesce(sum(l.amount), 0) from CASH_CASH_LOG l join CASH_MEMBER m on l.holder_id = m.id where m.username = ?",
                Long.class, username);
        return sum == null ? 0 : sum;
    }

    // 합계만으로는 몇 번 나눠 들어왔는지 몰라요. 건수는 따로 세요.
    public long depositCount(String username) {
        Long count = jdbc.queryForObject(
                "select count(*) from CASH_CASH_LOG l join CASH_MEMBER m on l.holder_id = m.id where m.username = ? and l.event_type = '충전__무통장입금'",
                Long.class, username);
        return count == null ? 0 : count;
    }
}
