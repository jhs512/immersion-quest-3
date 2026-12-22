package com.back.practice;

import com.back.boundedContext.market.app.MarketFacade;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

// 33강. 구매자의 장바구니에 상품을 담아요. 장바구니는 가입할 때 이미 만들어져 있어요.
@Service
@RequiredArgsConstructor
public class L33CartService {
    private final MarketFacade marketFacade;

    // 담은 뒤 장바구니의 품목 수를 돌려줘요.
    @Transactional
    public int addToCart(String username, int productId) {
        // TODO: marketFacade.findMemberByUsername(username)으로 구매자를 찾으세요.
        // TODO: marketFacade.findCartByBuyer(구매자)로 장바구니를 찾으세요.
        // TODO: marketFacade.findProductById(productId)로 상품을 찾아 cart.addItem(상품)을 부르세요.
        // TODO: cart.getItemsCount()를 돌려주세요.
        return 0;
    }
}
