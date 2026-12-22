package com.back.mq;

import com.back.practice.L30Sellers;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class S30Test extends MqSpringTest {
    @Autowired
    L30Sellers l30;

    @Test
    void sellersFromProducts() {
        List<String> truth = jdbc.queryForList(
                "select distinct m.username from MARKET_MEMBER m where exists (select 1 from MARKET_PRODUCT p where p.seller_id = m.id) order by m.username",
                String.class);
        assertThat(l30.sellerUsernames()).containsExactlyElementsOf(truth);
        assertThat(l30.sellerUsernames()).contains("user1", "user2", "user3").doesNotContain("admin");
    }
}
