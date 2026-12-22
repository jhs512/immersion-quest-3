package com.back.mq;

import com.back.boundedContext.market.app.MarketFacade;
import com.back.boundedContext.market.domain.Cart;
import com.back.practice.L34OrderService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import static org.assertj.core.api.Assertions.assertThat;

class S34Test extends MqSpringTest {
    @Autowired
    L34OrderService l34;
    @Autowired
    MarketFacade marketFacade;

    @Test
    void orderKeepsPriceAtThatTime() {
        int id = join("t34");
        tx().executeWithoutResult(s -> {
            Cart cart = marketFacade.findCartByBuyer(marketFacade.findMemberByUsername("t34").orElseThrow()).orElseThrow();
            for (int productId = 1; productId <= 4; productId++)
                cart.addItem(marketFacade.findProductById(productId).orElseThrow());
        });
        long expected = count("select sum(sale_price) from MARKET_PRODUCT where id between 1 and 4");

        int orderId = l34.order("t34");
        assertThat(orderId).isPositive();
        assertThat(count("select buyer_id from MARKET_ORDER where id = ?", orderId)).isEqualTo(id);
        assertThat(count("select sale_price from MARKET_ORDER where id = ?", orderId)).as("주문 금액").isEqualTo(expected);
        assertThat(count("select items_count from MARKET_CART where id = ?", id)).as("주문 뒤 장바구니는 비어요").isZero();

        long before = count("select sale_price from MARKET_PRODUCT where id = 1");
        try {
            jdbc.update("update MARKET_PRODUCT set sale_price = sale_price + 5000 where id = 1");
            assertThat(count("select sum(sale_price) from MARKET_ORDER_ITEM where order_id = ?", orderId))
                    .as("상품 가격이 바뀌어도 주문 품목의 가격은 그대로").isEqualTo(expected);
        } finally {
            jdbc.update("update MARKET_PRODUCT set sale_price = ? where id = 1", before);
        }
    }
}
