package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.List;

// 41강. 정산 업무에서는 회원을 "돈을 받을 사람(payee)"으로 봐요.
// 아직 지급하지 않은(payout_date가 비어 있는) 정산서를 가진 사람을 찾아요.
@Service
@RequiredArgsConstructor
public class L41Payees {
    private final JdbcTemplate jdbc;

    public List<String> openPayoutPayees() {
        // TODO: PAYOUT_PAYOUT(p)와 PAYOUT_MEMBER(m)를 p.payee_id = m.id로 이으세요.
        // TODO: p.payout_date is null 인 정산서의 m.username을 중복 없이 이름 순서로 읽으세요.
        return List.of();
    }
}
