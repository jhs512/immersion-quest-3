package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class L24WalletQuery {
    private final JdbcTemplate jdbc;

    // 24강. 지갑의 주인(holder_id)으로 회원 표와 이어 지갑 번호를 읽어요.
    public int walletIdOf(String username) {
        Integer id = jdbc.queryForObject(
                "select w.id from CASH_WALLET w join CASH_MEMBER m on w.holder_id = m.id where m.username = ?",
                Integer.class, username);
        return id == null ? -1 : id;
    }
}
