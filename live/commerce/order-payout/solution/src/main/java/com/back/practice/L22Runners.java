package com.back.practice;

import org.springframework.boot.ApplicationRunner;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.annotation.Order;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;

@Configuration
public class L22Runners {
    public static final List<String> LOG = new CopyOnWriteArrayList<>();

    // 22강. 숫자가 작을수록 먼저 실행돼요. 회원이 먼저예요.
    @Bean
    @Order(1)
    public ApplicationRunner l22MembersRunner() {
        return args -> LOG.add("members");
    }

    @Bean
    @Order(2)
    public ApplicationRunner l22PostsRunner() {
        return args -> LOG.add("posts");
    }
}
