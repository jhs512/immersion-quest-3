package com.back.practice;

import com.back.shared.post.dto.PostDto;
import com.back.shared.post.out.PostApiClient;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
@RequiredArgsConstructor
public class L31PostTitles {
    private final PostApiClient postApiClient;

    // 31강. HTTP 응답(PostDto 목록)에서 제목만 꺼내요.
    public List<String> titles() {
        return postApiClient.getItems().stream()
                .map(PostDto::getTitle)
                .toList();
    }
}
