package com.example.practice.order;

import org.apache.kafka.clients.admin.NewTopic;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;
import org.springframework.kafka.config.TopicBuilder;

import com.example.practice.PracticeNames;

// 주문 토픽을 미리 만들어요.
@Configuration
@Profile("order")
public class OrderTopicConfig {

    @Bean
    NewTopic orderTopic(PracticeNames names) {
        // 파티션을 하나로 둬야 오프셋 0, 1, 2가 한 줄로 이어져요.
        return TopicBuilder.name(names.getOrderTopic())
                .partitions(1)
                .replicas(1)
                .build();
    }
}
