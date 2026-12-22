package com.back.practice;

// 44강. 품목 하나의 판매 금액을 두 몫으로 나눠요.
// 정산 비율(payoutRate, 예: 90)만큼이 판매자 몫이고, 나머지가 수수료예요.
public class L44Split {
    // 돌려줄 배열: {수수료, 판매자 몫}
    public static long[] split(long salePrice, double payoutRate) {
        // TODO: com.back.boundedContext.market.domain.MarketPolicy의 두 계산 메서드를 쓰세요.
        // 조심하세요: 두 몫의 합은 언제나 salePrice와 같아야 해요.
        return new long[]{0, salePrice};
    }
}
