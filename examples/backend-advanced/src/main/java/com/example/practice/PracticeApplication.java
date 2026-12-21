package com.example.practice;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

// 실습 앱의 시작점이에요.
// 실행할 실습은 프로필(order 또는 search)로 골라요.
@SpringBootApplication
public class PracticeApplication {

    public static void main(String[] args) {
        // 두 실습은 결과를 출력한 뒤 연결을 닫아 터미널로 돌아가요.
        SpringApplication.run(PracticeApplication.class, args).close();
    }
}
