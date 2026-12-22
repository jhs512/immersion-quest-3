package com.back.practice;

// 38강. 숫자 세 개만 받아요. 알림 객체 없이 바로 시험할 수 있어요.
public class L38Shortfall {
    public static long shortfall(long salePrice, long pgPaymentAmount, long balance) {
        return Math.max(0, salePrice - (balance + pgPaymentAmount));
    }
}
