package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;

// 31강. 판매 쪽은 글 모듈 내부를 모르고, 글 목록을 HTTP로 요청해요.
@Service
@RequiredArgsConstructor
public class L31PostTitles {

    public List<String> titles() {
        // TODO: com.back.shared.post.out.PostApiClient를 final 필드로 받으세요.
        // TODO: postApiClient.getItems()의 각 글에서 getTitle()을 모아 돌려주세요.
        // 조심하세요: com.back.boundedContext.post 패키지의 클래스는 필드로 두지 않아요.
        return List.of();
    }
}
