package com.back.practice;

import com.back.global.eventPublisher.EventPublisher;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class L06Writer {
    public record Written(int authorId) {
    }

    private final EventPublisher eventPublisher;

    public void write(int authorId) {
        // 점수판을 모른 채 사실만 알려요.
        eventPublisher.publish(new Written(authorId));
    }
}
