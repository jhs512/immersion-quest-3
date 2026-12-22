package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
@RequiredArgsConstructor
public class L30Sellers {
    private final JdbcTemplate jdbc;

    // 30강. 상품을 가진 판매 쪽 회원만 판매자예요.
    public List<String> sellerUsernames() {
        return jdbc.queryForList(
                "select distinct m.username from MARKET_PRODUCT p join MARKET_MEMBER m on p.seller_id = m.id order by m.username",
                String.class);
    }
}
