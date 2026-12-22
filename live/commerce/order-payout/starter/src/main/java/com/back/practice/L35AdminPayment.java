package com.back.practice;

import com.back.shared.market.event.MarketOrderPaymentRequestedEvent;

// 35강. 관리자가 "얼마가 모자라나요?"만 알고 싶어요.
// 그런데 이 입구는 결제 요청 알림 전체를 받아야 계산할 수 있어요. 불편한 입구예요.
// 38강에서 숫자만 받는 입구를 따로 만들어요. 비교하려고 이 파일은 지우지 않아요.
public class L35AdminPayment {
    public long shortfall(MarketOrderPaymentRequestedEvent event, long balance) {
        // TODO: 주문 금액 event.getOrder().getSalePrice()에서
        //       잔액 balance와 카드 결제액 event.getPgPaymentAmount()를 뺀 값을 돌려주세요.
        // TODO: 모자라지 않으면 0이에요. 음수를 돌려주면 안 돼요.
        return 0;
    }
}
