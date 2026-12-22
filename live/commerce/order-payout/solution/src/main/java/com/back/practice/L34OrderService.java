package com.back.practice;

import com.back.boundedContext.market.app.MarketFacade;
import com.back.boundedContext.market.domain.Cart;
import com.back.boundedContext.market.domain.MarketMember;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class L34OrderService {
    private final MarketFacade marketFacade;

    // 34강. 주문이 만들어질 때 품목마다 그 순간의 가격을 복사해 둬요. 장바구니는 비워져요.
    @Transactional
    public int order(String username) {
        MarketMember buyer = marketFacade.findMemberByUsername(username).orElseThrow();
        Cart cart = marketFacade.findCartByBuyer(buyer).orElseThrow();
        return marketFacade.createOrder(cart).getData().getId();
    }
}
