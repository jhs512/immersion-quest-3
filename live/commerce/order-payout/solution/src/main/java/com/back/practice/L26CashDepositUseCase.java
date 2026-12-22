package com.back.practice;

import com.back.boundedContext.cash.app.CashSupport;
import com.back.boundedContext.cash.domain.CashLog;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class L26CashDepositUseCase {
    private final CashSupport cashSupport;

    // 26강. 입금 한 가지 일만 해요. 거래는 창구(CashFacade)가 열어요.
    public void deposit(int holderId, long amount) {
        cashSupport.findWalletByHolderId(holderId).orElseThrow()
                .credit(amount, CashLog.EventType.충전__무통장입금);
    }
}
