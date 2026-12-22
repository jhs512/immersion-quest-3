package com.back.shared.market.out;

import com.back.global.exception.DomainException;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.util.Map;

// 네트워크 요청 없이 승인과 거절을 재현하는 수업 전용 대역이에요.
@Service
public class TossPaymentsService {
    // 37강. 받을 키는 코드가 아니라 application.yml에서 읽어요.
    private final String practiceKey;

    public TossPaymentsService(@Value("${custom.payment.practiceKey}") String practiceKey) {
        this.practiceKey = practiceKey;
    }

    public Map<String, Object> confirmCardPayment(String paymentKey, String orderId, long amount) {
        if (!practiceKey.equals(paymentKey) || amount < 0)
            throw new DomainException("400-6", "실습 결제가 거절됐어요.");
        return Map.of("orderId", orderId, "totalAmount", amount, "status", "DONE");
    }
}
