package com.back.mq;

import com.back.boundedContext.cash.app.CashFacade;
import com.back.practice.L26CashDepositUseCase;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import static org.assertj.core.api.Assertions.assertThat;

class S26Test extends MqSpringTest {
    @Autowired
    CashFacade cashFacade;

    @Test
    void facadeDelegatesDeposit() {
        assertThat(hasFieldOfType(CashFacade.class, L26CashDepositUseCase.class))
                .as("CashFacade가 L26CashDepositUseCase를 필드로 받아야 해요").isTrue();
        int id = join("t26");
        cashFacade.deposit(id, 3_000);
        cashFacade.deposit(id, 3_000);
        assertThat(count("select balance from CASH_WALLET where holder_id = ?", id)).isEqualTo(6_000);
        assertThat(count("select count(*) from CASH_CASH_LOG where holder_id = ? and event_type = '충전__무통장입금'", id))
                .as("입금마다 내역 한 줄").isEqualTo(2);
    }
}
