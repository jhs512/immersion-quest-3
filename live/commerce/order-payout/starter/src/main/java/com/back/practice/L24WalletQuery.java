package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

// 24강. 한 사람에게 지갑 하나예요. 지갑 번호가 무엇인지 표에서 직접 읽어요.
@Service
@RequiredArgsConstructor
public class L24WalletQuery {
    private final JdbcTemplate jdbc;

    public int walletIdOf(String username) {
        // TODO: CASH_WALLET(w)과 CASH_MEMBER(m)를 w.holder_id = m.id로 이어 붙이세요.
        // TODO: m.username = ? 인 지갑의 w.id를 jdbc.queryForObject(sql, Integer.class, username)로 읽으세요.
        return -1;
    }
}
