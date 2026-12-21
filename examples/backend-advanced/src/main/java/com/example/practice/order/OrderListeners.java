package com.example.practice.order;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;

import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

// 도착한 주문을 읽는 두 구독자예요.
@Component
@Profile("order")
public class OrderListeners {

    private static final Logger log = LoggerFactory.getLogger(OrderListeners.class);

    // 각 그룹이 받은 주문을 모아 둬요. 실행 끝에 비교할 때 써요.
    final List<String> delivered = new CopyOnWriteArrayList<>();
    final List<String> counted = new CopyOnWriteArrayList<>();

    // topics는 읽을 곳, groupId는 함께 읽는 팀이에요.
    // #{...}는 실행마다 바뀌는 실습 전용 이름을 넣어요.
    @KafkaListener(topics = "#{@practiceNames.orderTopic}", groupId = "#{@practiceNames.deliveryGroup}")
    public void onDelivery(ConsumerRecord<String, String> record) {
        delivered.add(record.value());
        log.info("[배송 그룹] 주문={} 오프셋={}", record.value(), record.offset());
    }

    // 그룹이 다르면 같은 주문을 따로 한 번 더 받아요.
    @KafkaListener(topics = "#{@practiceNames.orderTopic}", groupId = "#{@practiceNames.statsGroup}")
    public void onStats(ConsumerRecord<String, String> record) {
        counted.add(record.value());
        log.info("[통계 그룹] 주문={} 오프셋={}", record.value(), record.offset());
    }
}
