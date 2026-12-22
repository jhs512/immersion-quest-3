package com.back.practice;

// 40강. 쿠폰도 다른 기록과 연결될 때 종류 코드가 필요해요.
// TODO: com.back.standard.modelType.HasModelTypeCode를 구현하고 종류 코드 "Coupon"을 돌려주세요.
public class L40Coupon {
    private final int id;

    public L40Coupon(int id) {
        this.id = id;
    }

    public int getId() {
        return id;
    }
}
