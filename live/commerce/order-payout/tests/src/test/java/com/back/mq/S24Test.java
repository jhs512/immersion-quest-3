package com.back.mq;

import com.back.practice.L24WalletQuery;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import static org.assertj.core.api.Assertions.assertThat;

class S24Test extends MqSpringTest {
    @Autowired
    L24WalletQuery l24;

    @Test
    void oneWalletPerMember() {
        assertThat(l24.walletIdOf("user1")).as("user1 지갑 번호").isEqualTo(4);
        assertThat(l24.walletIdOf("holding")).as("holding 지갑 번호").isEqualTo(2);
        int id = join("t24");
        assertThat(l24.walletIdOf("t24")).as("새 회원의 지갑 번호는 회원 번호와 같아요").isEqualTo(id);
        assertThat(count("select count(*) from CASH_WALLET where holder_id = ?", id)).as("지갑은 하나").isEqualTo(1);
    }
}
