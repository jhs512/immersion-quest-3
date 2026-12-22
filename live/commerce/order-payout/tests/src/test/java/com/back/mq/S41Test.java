package com.back.mq;

import com.back.practice.L41Payees;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import java.util.List;
import java.util.Map;
import java.util.TreeSet;

import static org.assertj.core.api.Assertions.assertThat;

class S41Test extends MqSpringTest {
    @Autowired
    L41Payees l41;

    @Test
    void payeesWithOpenPayout() {
        TreeSet<String> truth = new TreeSet<>();
        List<Map<String, Object>> payouts = jdbc.queryForList("select payee_id, payout_date from PAYOUT_PAYOUT");
        for (Map<String, Object> row : payouts) {
            if (row.get("PAYOUT_DATE") != null) continue;
            truth.add(jdbc.queryForObject("select username from PAYOUT_MEMBER where id = ?", String.class, row.get("PAYEE_ID")));
        }
        assertThat(truth).as("열린 정산서가 하나 이상 있어야 비교할 수 있어요").isNotEmpty();
        assertThat(l41.openPayoutPayees()).containsExactlyElementsOf(truth);
    }
}
