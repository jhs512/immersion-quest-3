package com.back.practice;

import org.springframework.boot.ApplicationRunner;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.annotation.Order;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;

// 22강. 앱을 켤 때 실행되는 준비 작업 두 개예요.
// 회원이 먼저 있어야 글을 쓸 수 있어요.
@Configuration
public class L22Runners {
    public static final List<String> LOG = new CopyOnWriteArrayList<>();

    // TODO: 회원 준비가 글 준비보다 먼저 실행되도록 @Order 숫자를 고치세요.
    @Bean
    @Order(2)
    public ApplicationRunner l22MembersRunner() {
        return args -> LOG.add("members");
    }

    @Bean
    @Order(1)
    public ApplicationRunner l22PostsRunner() {
        return args -> LOG.add("posts");
    }
}
