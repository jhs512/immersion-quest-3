package com.example.practice.order;

import org.apache.kafka.clients.producer.RecordMetadata;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.stereotype.Component;

import com.example.practice.PracticeNames;

// 주문을 Kafka에 맡기는 쪽이에요.
@Component
@Profile("order")
public class OrderProducer {

    private static final Logger log = LoggerFactory.getLogger(OrderProducer.class);

    private final KafkaTemplate<String, String> kafkaTemplate;
    private final PracticeNames names;

    public OrderProducer(KafkaTemplate<String, String> kafkaTemplate, PracticeNames names) {
        this.kafkaTemplate = kafkaTemplate;
        this.names = names;
    }

    public void send(String order) throws Exception {
        // 앞은 보낼 곳(토픽), 뒤는 내용(주문)이에요.
        // get()은 Kafka가 보관을 마칠 때까지 기다려요.
        RecordMetadata meta = kafkaTemplate.send(names.getOrderTopic(), order).get().getRecordMetadata();

        // 보관 성공 기록이에요. 배송이 끝났다는 뜻은 아니에요.
        log.info("[보냄] 주문={} 토픽={} 오프셋={}", order, meta.topic(), meta.offset());
    }
}
