package com.back.mq;

import com.back.practice.L33CartService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import static org.assertj.core.api.Assertions.assertThat;

class S33Test extends MqSpringTest {
    @Autowired
    L33CartService l33;

    @Test
    void addToCart() {
        int id = join("t33");
        assertThat(count("select items_count from MARKET_CART where id = ?", id)).as("가입 때 빈 장바구니").isZero();
        assertThat(l33.addToCart("t33", 1)).isEqualTo(1);
        assertThat(l33.addToCart("t33", 2)).isEqualTo(2);
        assertThat(count("select items_count from MARKET_CART where id = ?", id)).as("저장된 품목 수").isEqualTo(2);
        assertThat(count("select count(*) from MARKET_CART_ITEM where cart_id = ?", id)).as("품목 행").isEqualTo(2);
    }
}
