package com.back.practice;

import com.back.shared.market.event.MarketOrderPaymentRequestedEvent;

// 35강. 결합된 버전. 계산만 하려 해도 결제 요청 알림 전체를 만들어 넘겨야 해요.
public class L35AdminPayment {
    public long shortfall(MarketOrderPaymentRequestedEvent event, long balance) {
        long salePrice = event.getOrder().getSalePrice();
        long pgPaymentAmount = event.getPgPaymentAmount();
        // 모자란 금액만 알려 줘요. 남으면 0이에요.
        return Math.max(0, salePrice - (balance + pgPaymentAmount));
    }
}
