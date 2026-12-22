package com.back.practice;

import com.back.boundedContext.market.app.MarketFacade;
import com.back.boundedContext.market.domain.MarketMember;
import com.back.shared.post.dto.PostDto;
import com.back.shared.post.out.PostApiClient;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class L32ProductFromPost {
    private final PostApiClient postApiClient;
    private final MarketFacade marketFacade;

    // 32강. 글의 내용은 복사하고, 출처(종류 코드 + 번호)를 남겨 원본을 다시 찾을 수 있게 해요.
    @Transactional
    public int create(String sellerUsername, int postId, long price) {
        PostDto post = postApiClient.getItem(postId);
        MarketMember seller = marketFacade.findMemberByUsername(sellerUsername).orElseThrow();
        return marketFacade.createProduct(
                seller,
                post.getModelTypeCode(),
                post.getId(),
                post.getTitle(),
                post.getContent(),
                price,
                price
        ).getId();
    }
}
