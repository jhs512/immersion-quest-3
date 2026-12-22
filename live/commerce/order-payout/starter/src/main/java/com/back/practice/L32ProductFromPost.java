package com.back.practice;

import com.back.boundedContext.market.app.MarketFacade;
import com.back.shared.post.out.PostApiClient;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

// 32강. 글 하나를 상품으로 복사해요. 어느 글에서 왔는지 출처를 함께 남겨요.
@Service
@RequiredArgsConstructor
public class L32ProductFromPost {
    private final PostApiClient postApiClient;
    private final MarketFacade marketFacade;

    // 만든 상품 번호를 돌려줘요.
    @Transactional
    public int create(String sellerUsername, int postId, long price) {
        // TODO: postApiClient.getItem(postId)로 글을 받으세요.
        // TODO: marketFacade.findMemberByUsername(sellerUsername)으로 판매자를 찾으세요.
        // TODO: marketFacade.createProduct(판매자, 글.getModelTypeCode(), 글.getId(), 글.getTitle(), 글.getContent(), price, price)
        return 0;
    }
}
