package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

// 48강. 정산서에 "지급 완료"가 찍혔다고 돈이 지갑에 들어간 건 아니에요. 지갑 내역에서 직접 확인해요.
@Service
@RequiredArgsConstructor
public class L48PayoutReceipt {
    private final JdbcTemplate jdbc;

    // 한 사람이 지갑으로 받은 정산 금액의 합
    public long receivedOf(String username) {
        // TODO: CASH_CASH_LOG(l)와 CASH_MEMBER(m)를 l.holder_id = m.id로 이으세요.
        // TODO: event_type이 '정산수령__상품판매_대금' 또는 '정산수령__상품판매_수수료'인 amount를 더하세요.
        return 0;
    }
}
