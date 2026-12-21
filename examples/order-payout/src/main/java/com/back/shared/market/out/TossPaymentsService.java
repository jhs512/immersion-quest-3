package com.back.shared.market.out;

import com.back.global.exception.DomainException;
import org.springframework.stereotype.Service;
import java.util.Map;

// 네트워크 요청 없이 승인과 거절을 재현하는 수업 전용 대역이에요.
@Service
public class TossPaymentsService {
    public Map<String, Object> confirmCardPayment(String paymentKey, String orderId, long amount) {
        // 실습용 키 하나만 받아요. 실제 결제 정보는 넣지 마세요.
        if (!"practice-ok".equals(paymentKey) || amount < 0)
            throw new DomainException("400-6", "실습 결제가 거절됐어요.");
        return Map.of("orderId", orderId, "totalAmount", amount, "status", "DONE");
    }
}
