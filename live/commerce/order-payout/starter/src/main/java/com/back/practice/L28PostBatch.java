package com.back.practice;

import com.back.boundedContext.post.app.PostFacade;
import com.back.boundedContext.post.domain.PostMember;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;

// 28강. 제목 목록을 한 묶음으로 써요.
// 빈 제목이 하나라도 있으면 글도, 점수도 남지 않아야 해요.
@Service
@RequiredArgsConstructor
public class L28PostBatch {
    private final PostFacade postFacade;

    // TODO: 이 메서드 전체를 거래 하나로 묶으세요.
    public int writeAll(String username, List<String> titles) {
        PostMember author = postFacade.findMemberByUsername(username).orElseThrow();
        int written = 0;

        for (String title : titles) {
            // TODO: title이 비었으면(isBlank) new DomainException("400-1", "제목이 비었어요.")을 던지세요.
            postFacade.write(author, title, "내용");
            written++;
        }

        return written;
    }
}
