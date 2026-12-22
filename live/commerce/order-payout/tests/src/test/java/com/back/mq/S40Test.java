package com.back.mq;

import com.back.practice.L40Coupon;
import com.back.standard.modelType.HasModelTypeCode;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class S40Test {
    @Test
    void couponKeepsContract() {
        Object coupon = new L40Coupon(1);
        assertThat(coupon).as("HasModelTypeCode 약속을 구현해야 해요").isInstanceOf(HasModelTypeCode.class);
        assertThat(((HasModelTypeCode) coupon).getModelTypeCode()).isEqualTo("Coupon");
    }
}
