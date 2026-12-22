package com.back.practice;

import com.back.boundedContext.post.app.PostFacade;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

// 02강. 글마다 작성자가 붙어 있어요. 한 사람이 쓴 글 수를 세요.
@Service
@RequiredArgsConstructor
public class L02PostCount {
    private final PostFacade postFacade;

    // 글의 작성자는 지연 로딩이에요. 거래 안에서 읽어야 해요.
    @Transactional(readOnly = true)
    public long countByUsername(String username) {
        // TODO: postFacade.findByOrderByIdDesc()에서 작성자 username이 같은 글만 세세요.
        return 0;
    }
}
