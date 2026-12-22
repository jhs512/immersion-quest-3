package com.back.practice;

import com.back.standard.modelType.HasModelTypeCode;

// 40강. 약속(인터페이스)을 구현하면 컴파일러가 메서드 이름과 모양을 지켜 줘요.
// 그래도 돌려주는 글자("Coupon")가 맞는지는 테스트로 확인해야 해요.
public class L40Coupon implements HasModelTypeCode {
    private final int id;

    public L40Coupon(int id) {
        this.id = id;
    }

    public int getId() {
        return id;
    }

    @Override
    public String getModelTypeCode() {
        return "Coupon";
    }
}
