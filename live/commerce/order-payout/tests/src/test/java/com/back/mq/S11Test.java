package com.back.mq;

import com.back.global.rsData.RsData;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class S11Test {
    @Test
    void readsStatusFromResultCode() {
        assertThat(new RsData<>("201-1", "생성").getStatusCode()).isEqualTo(201);
        assertThat(new RsData<>("201-1", "생성").isSuccess()).isTrue();
        assertThat(new RsData<>("200-1", "없음", 0).isSuccess()).isTrue();
        assertThat(new RsData<>("409-1", "중복").getStatusCode()).isEqualTo(409);
        assertThat(new RsData<>("409-1", "중복").isSuccess()).isFalse();
        assertThat(new RsData<>("400-6", "거절").isSuccess()).isFalse();
    }
}
