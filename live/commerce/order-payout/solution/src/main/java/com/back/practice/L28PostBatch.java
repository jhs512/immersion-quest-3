package com.back.practice;

import com.back.boundedContext.post.app.PostFacade;
import com.back.boundedContext.post.domain.PostMember;
import com.back.global.exception.DomainException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
@RequiredArgsConstructor
public class L28PostBatch {
    private final PostFacade postFacade;

    // 28강. 묶음 전체가 거래 하나예요. 작성 알림(AFTER_COMMIT)도 확정된 뒤에만 나가요.
    @Transactional
    public int writeAll(String username, List<String> titles) {
        PostMember author = postFacade.findMemberByUsername(username).orElseThrow();
        int written = 0;

        for (String title : titles) {
            if (title == null || title.isBlank())
                throw new DomainException("400-1", "제목이 비었어요.");
            postFacade.write(author, title, "내용");
            written++;
        }

        return written;
    }
}
