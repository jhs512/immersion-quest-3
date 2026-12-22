package com.back.mq;

import com.back.practice.L43SellerSales;
import com.back.shared.market.out.MarketApiClient;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import java.util.HashMap;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;

class S43Test extends MqSpringTest {
    @Autowired
    L43SellerSales l43;

    @Test
    void salesSplitBySeller() {
        assertThat(hasFieldFromPackage(L43SellerSales.class, "com.back.boundedContext.market")).as("판매 모듈 내부를 모르게").isFalse();
        assertThat(hasFieldOfType(L43SellerSales.class, MarketApiClient.class)).isTrue();
        Map<Integer, Long> truth = new HashMap<>();
        jdbc.queryForList("select p.seller_id s, sum(oi.sale_price) t from MARKET_ORDER_ITEM oi join MARKET_PRODUCT p on oi.product_id = p.id where oi.order_id = 1 group by p.seller_id")
                .forEach(r -> truth.put(((Number) r.get("S")).intValue(), ((Number) r.get("T")).longValue()));
        assertThat(truth).as("1번 주문에는 판매자가 둘").hasSize(2);
        assertThat(l43.salesBySeller(1)).containsExactlyInAnyOrderEntriesOf(truth);
    }
}
