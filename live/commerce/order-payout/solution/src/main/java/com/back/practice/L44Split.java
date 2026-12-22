package com.back.practice;

import com.back.boundedContext.market.domain.MarketPolicy;

public class L44Split {
    // 44강. 판매자 몫을 반올림해 먼저 구하고, 수수료는 "판매 금액 - 판매자 몫"이에요.
    // 그래서 두 몫의 합은 언제나 판매 금액과 같아요.
    public static long[] split(long salePrice, double payoutRate) {
        long fee = MarketPolicy.calculatePayoutFee(salePrice, payoutRate);
        long sellerAmount = MarketPolicy.calculateSalePriceWithoutFee(salePrice, payoutRate);
        return new long[]{fee, sellerAmount};
    }
}
