package com.back.mq;

import com.back.practice.L48PayoutReceipt;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import static org.assertj.core.api.Assertions.assertThat;

class S48Test extends MqSpringTest {
    @Autowired
    L48PayoutReceipt l48;

    @Test
    void walletMatchesCompletedPayouts() {
        for (String username : new String[]{"user1", "user2", "system", "admin"}) {
            long paid = count("select coalesce(sum(p.amount), 0) from PAYOUT_PAYOUT p join PAYOUT_MEMBER m on p.payee_id = m.id where m.username = ? and p.payout_date is not null", username);
            assertThat(l48.receivedOf(username)).as(username + ": 지급 완료된 정산서 금액 = 지갑 수령 내역").isEqualTo(paid);
        }
        assertThat(l48.receivedOf("user1")).as("user1은 판매 대금을 받았어요").isPositive();
    }
}
