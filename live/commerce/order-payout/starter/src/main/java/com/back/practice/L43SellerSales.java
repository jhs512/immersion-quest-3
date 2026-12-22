package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.Map;

// 43강. 주문 하나에 판매자가 여럿일 수 있어요. 총액만으로는 누구 몫인지 몰라요.
// 정산 쪽은 판매 모듈 내부를 모르고 주문 품목을 HTTP로 요청해요.
@Service
@RequiredArgsConstructor
public class L43SellerSales {

    // 판매자 번호 → 그 판매자 품목의 salePrice 합계
    public Map<Integer, Long> salesBySeller(int orderId) {
        // TODO: com.back.shared.market.out.MarketApiClient를 final 필드로 받으세요.
        // TODO: getOrderItems(orderId)를 sellerId로 묶어 salePrice를 더하세요.
        return Map.of();
    }
}
