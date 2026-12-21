package com.example.practice.order;

import java.util.List;
import java.util.Map;

import org.apache.kafka.clients.admin.AdminClient;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Profile;
import org.springframework.kafka.core.KafkaAdmin;
import org.springframework.kafka.config.KafkaListenerEndpointRegistry;
import org.springframework.stereotype.Component;

import com.example.practice.PracticeNames;

// order 프로필로 켜면 주문 A, B를 보내고 두 그룹의 수신 기록을 보여 줘요.
@Component
@Profile("order")
public class OrderDemo implements CommandLineRunner {

    private static final Logger log = LoggerFactory.getLogger(OrderDemo.class);

    private final OrderProducer producer;
    private final OrderListeners listeners;
    private final KafkaListenerEndpointRegistry registry;
    private final KafkaAdmin kafkaAdmin;
    private final PracticeNames names;

    public OrderDemo(OrderProducer producer, OrderListeners listeners, KafkaAdmin kafkaAdmin, PracticeNames names,
                     KafkaListenerEndpointRegistry registry) {
        this.registry = registry;
        this.producer = producer;
        this.listeners = listeners;
        this.kafkaAdmin = kafkaAdmin;
        this.names = names;
    }

    @Override
    public void run(String... args) throws Exception {
        log.info("이번 실습 토픽: {}", names.getOrderTopic());

        // 1~3줄만 바꿔 보는 곳이에요. 주문 내용을 바꾸거나 한 줄을 더해 보세요.
        producer.send("A");
        producer.send("B");

        // 리스너가 읽을 시간을 줘요. 두 그룹 모두 2건을 받으면 바로 넘어가요.
        for (int i = 0; i < 30 && (listeners.delivered.size() < 2 || listeners.counted.size() < 2); i++) {
            Thread.sleep(500);
        }

        log.info("[결과] 배송 그룹이 받은 주문 {}", listeners.delivered);
        log.info("[결과] 통계 그룹이 받은 주문 {}", listeners.counted);

        // 구독이 끝난 다음 토픽을 지워야 다시 읽으려는 요청이 없어요.
        registry.stop();
        // 이번 실행에서 만든 토픽만 지워요.
        Map<String, Object> config = kafkaAdmin.getConfigurationProperties();
        try (AdminClient admin = AdminClient.create(config)) {
            admin.deleteTopics(List.of(names.getOrderTopic())).all().get();
            log.info("정리: 토픽 {} 삭제", names.getOrderTopic());
        }
    }
}
