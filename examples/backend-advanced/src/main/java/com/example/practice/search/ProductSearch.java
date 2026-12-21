package com.example.practice.search;

import java.util.List;

import org.springframework.context.annotation.Profile;
import org.springframework.data.elasticsearch.client.elc.NativeQuery;
import org.springframework.data.elasticsearch.core.ElasticsearchOperations;
import org.springframework.data.elasticsearch.core.SearchHit;
import org.springframework.stereotype.Component;

// 검색어를 보고 두 검색 경로 중 하나를 골라요.
@Component
@Profile("search")
public class ProductSearch {

    private final ElasticsearchOperations operations;

    public ProductSearch(ElasticsearchOperations operations) {
        this.operations = operations;
    }

    public List<Product> search(String input) {
        // 앞뒤 공백을 지워요. 남는 게 없으면 요청을 보내지 않아요.
        String keyword = input == null ? "" : input.trim();
        if (keyword.isEmpty()) {
            throw new IllegalArgumentException("검색어가 비어 있어요");
        }

        NativeQuery query;
        if (Initials.isInitialsOnly(keyword)) {
            // 초성만 들어오면 initials의 앞부분을 비교해요(prefix).
            query = NativeQuery.builder()
                    .withQuery(q -> q.prefix(p -> p.field("initials").value(keyword)))
                    .build();
        } else {
            // 일반어는 name에 match를 써요. 검색 분석기가 동의어를 적용해요.
            query = NativeQuery.builder()
                    .withQuery(q -> q.match(m -> m.field("name").query(keyword)))
                    .build();
        }

        // 결과 묶음에서 상품만 꺼내요.
        return operations.search(query, Product.class).stream()
                .map(SearchHit::getContent)
                .toList();
    }
}
