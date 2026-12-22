package com.back.practice;

import com.back.boundedContext.market.app.MarketFacade;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

// 34강. 장바구니를 주문으로 바꿔요. 주문 품목에는 주문 당시 가격이 남아요.
@Service
@RequiredArgsConstructor
public class L34OrderService {
    private final MarketFacade marketFacade;

    // 만든 주문 번호를 돌려줘요.
    @Transactional
    public int order(String username) {
        // TODO: 구매자와 장바구니를 찾으세요.
        // TODO: marketFacade.createOrder(cart).getData().getId()를 돌려주세요.
        return 0;
    }
}
