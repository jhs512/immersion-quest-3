package com.back;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.data.jpa.repository.config.EnableJpaAuditing;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication
@EnableJpaAuditing
@EnableScheduling
public class BackApplication {

    // 스케줄 시각과 실행 키를 같은 시간대로 맞춰요.
    @org.springframework.context.annotation.Bean
    java.time.Clock payoutClock() {
        return java.time.Clock.system(java.time.ZoneId.of("Asia/Seoul"));
    }

    public static void main(String[] args) {
        SpringApplication.run(BackApplication.class, args);
    }

}
