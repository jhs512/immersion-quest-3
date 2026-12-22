package com.back.mq;

import com.back.practice.L25Ledger;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import static org.assertj.core.api.Assertions.assertThat;

class S25Test extends MqSpringTest {
    @Autowired
    L25Ledger l25;

    @Test
    void logsMatchBalance() {
        for (String username : new String[]{"user1", "user2", "holding", "system"}) {
            long balance = count("select w.balance from CASH_WALLET w join CASH_MEMBER m on w.holder_id = m.id where m.username = ?", username);
            assertThat(l25.sumOfLogs(username)).as(username + "의 내역 합계 = 지갑 잔액").isEqualTo(balance);
        }
        assertThat(l25.sumOfLogs("user1")).isNotZero();
        assertThat(l25.depositCount("user1")).as("user1 무통장 입금 건수(H2 기준)").isEqualTo(
                count("select count(*) from CASH_CASH_LOG l join CASH_MEMBER m on l.holder_id = m.id where m.username = 'user1' and l.event_type = '충전__무통장입금'"));
        assertThat(l25.depositCount("user1")).isNotEqualTo(l25.depositCount("user2"));
    }
}
