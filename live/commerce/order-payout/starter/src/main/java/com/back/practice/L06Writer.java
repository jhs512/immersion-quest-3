package com.back.practice;

import com.back.global.eventPublisher.EventPublisher;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

// 06강. 글 쪽은 "글을 썼다"는 사실만 알려요. 점수는 회원 쪽이 정해요.
@Service
@RequiredArgsConstructor
public class L06Writer {
    // 알림에 담을 사실은 작성자 번호 하나예요.
    public record Written(int authorId) {
    }

    private final EventPublisher eventPublisher;

    public void write(int authorId) {
        // TODO: eventPublisher로 Written 알림을 보내세요. 점수 계산은 여기서 하지 않아요.
    }
}
