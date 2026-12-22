package com.back.mq;

import com.back.practice.L32ProductFromPost;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;

class S32Test extends MqSpringTest {
    @Autowired
    L32ProductFromPost l32;

    @Test
    void productKeepsSource() {
        int sellerId = join("t32");
        int productId = l32.create("t32", 2, 12_000);
        assertThat(productId).as("만든 상품 번호").isPositive();
        Map<String, Object> row = jdbc.queryForMap(
                "select seller_id, source_type_code, source_id, name, price, sale_price from MARKET_PRODUCT where id = ?", productId);
        String postTitle = jdbc.queryForObject("select title from POST_POST where id = 2", String.class);
        assertThat(((Number) row.get("SELLER_ID")).intValue()).isEqualTo(sellerId);
        assertThat(row.get("SOURCE_TYPE_CODE")).as("출처 종류").isEqualTo("Post");
        assertThat(((Number) row.get("SOURCE_ID")).intValue()).as("출처 번호").isEqualTo(2);
        assertThat(row.get("NAME")).as("상품 이름은 글 제목에서 복사").isEqualTo(postTitle);
        assertThat(((Number) row.get("PRICE")).longValue()).isEqualTo(12_000);
        assertThat(((Number) row.get("SALE_PRICE")).longValue()).isEqualTo(12_000);
    }
}
