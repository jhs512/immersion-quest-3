package com.example.practice;

import java.util.UUID;

import org.springframework.stereotype.Component;

// 실행할 때마다 새 이름을 만들어요.
// 토픽·그룹·인덱스가 앞 실행이나 다른 데이터와 섞이지 않게 하려는 거예요.
@Component("practiceNames")
public class PracticeNames {

    // 실행 하나를 구별하는 짧은 번호예요.
    private final String runId = UUID.randomUUID().toString().substring(0, 8);

    public String getRunId() {
        return runId;
    }

    // 주문을 적는 토픽이에요.
    public String getOrderTopic() {
        return "practice-orders-" + runId;
    }

    // 배송 그룹과 통계 그룹은 서로 다른 위치(오프셋)를 가져요.
    public String getDeliveryGroup() {
        return "practice-delivery-" + runId;
    }

    public String getStatsGroup() {
        return "practice-stats-" + runId;
    }

    // 상품을 담는 인덱스예요. Elasticsearch 인덱스 이름은 소문자여야 해요.
    public String getProductIndex() {
        return "practice-products-" + runId;
    }
}
