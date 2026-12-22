package com.back.practice;

import com.back.boundedContext.market.app.MarketFacade;
import com.back.boundedContext.market.domain.Cart;
import com.back.boundedContext.market.domain.MarketMember;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class L33CartService {
    private final MarketFacade marketFacade;

    // 33강. 장바구니(한 사람에 하나)와 품목(여러 개)은 따로 세요.
    @Transactional
    public int addToCart(String username, int productId) {
        MarketMember buyer = marketFacade.findMemberByUsername(username).orElseThrow();
        Cart cart = marketFacade.findCartByBuyer(buyer).orElseThrow();
        cart.addItem(marketFacade.findProductById(productId).orElseThrow());
        return cart.getItemsCount();
    }
}
