package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class L48PayoutReceipt {
    private final JdbcTemplate jdbc;

    // 48강. 완료 표시가 아니라 지갑 내역에 실제로 들어온 금액을 더해요.
    public long receivedOf(String username) {
        Long sum = jdbc.queryForObject(
                "select coalesce(sum(l.amount), 0) from CASH_CASH_LOG l join CASH_MEMBER m on l.holder_id = m.id "
                        + "where m.username = ? and l.event_type in ('정산수령__상품판매_대금', '정산수령__상품판매_수수료')",
                Long.class, username);
        return sum == null ? 0 : sum;
    }
}
