package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.List;

// 30강. 판매 업무에서는 회원을 "판매자"로 봐요. 상품을 가진 판매자를 찾아요.
@Service
@RequiredArgsConstructor
public class L30Sellers {
    private final JdbcTemplate jdbc;

    public List<String> sellerUsernames() {
        // TODO: MARKET_PRODUCT(p)와 MARKET_MEMBER(m)를 p.seller_id = m.id로 이으세요.
        // TODO: 중복 없이(distinct) m.username을 이름 순서로 읽으세요. jdbc.queryForList(sql, String.class)
        return List.of();
    }
}
