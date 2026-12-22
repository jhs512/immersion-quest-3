package com.back.practice;

import com.back.boundedContext.cash.app.CashSupport;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

// 26강. 입금 한 가지 일만 하는 유스케이스예요. 창구(CashFacade)는 이 클래스에 일을 넘겨요.
@Service
@RequiredArgsConstructor
public class L26CashDepositUseCase {
    private final CashSupport cashSupport;

    public void deposit(int holderId, long amount) {
        // TODO: cashSupport.findWalletByHolderId(holderId)로 지갑을 찾으세요.
        // TODO: wallet.credit(amount, CashLog.EventType.충전__무통장입금)을 부르세요.
    }
}
