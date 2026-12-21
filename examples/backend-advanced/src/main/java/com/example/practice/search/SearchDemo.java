package com.example.practice.search;

import java.util.List;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Profile;
import org.springframework.data.elasticsearch.core.ElasticsearchOperations;
import org.springframework.data.elasticsearch.core.IndexOperations;
import org.springframework.stereotype.Component;

import com.example.practice.PracticeNames;

// search 프로필로 켜면 상품 두 개를 저장하고 검색어 몇 개로 찾아 봐요.
@Component
@Profile("search")
public class SearchDemo implements CommandLineRunner {

    private static final Logger log = LoggerFactory.getLogger(SearchDemo.class);

    private final ElasticsearchOperations operations;
    private final ProductSearch productSearch;
    private final PracticeNames names;

    public SearchDemo(ElasticsearchOperations operations, ProductSearch productSearch, PracticeNames names) {
        this.operations = operations;
        this.productSearch = productSearch;
        this.names = names;
    }

    @Override
    public void run(String... args) {
        IndexOperations index = operations.indexOps(Product.class);
        log.info("이번 실습 인덱스: {}", names.getProductIndex());

        try {
            // 설정(분석기)과 매핑(필드 종류)을 넣어 전용 인덱스를 만들어요.
            index.createWithMapping();

            // 상품 두 개를 저장해요. 초성은 생성자에서 만들어져요.
            operations.save(new Product("1", "노트북 거치대"));
            operations.save(new Product("2", "마우스"));
            // 저장한 문서가 바로 검색되도록 새로고침해요.
            index.refresh();

            // 저장한 initials 값을 다시 읽어 봐요.
            Product saved = operations.get("1", Product.class);
            log.info("[저장] {}", saved);

            // 1~3줄만 바꿔 보는 곳이에요. 검색어를 바꾸거나 한 줄을 더해 보세요.
            for (String input : List.of("노트북", "랩탑", "ㄴㅌㅂ", "ㄱㅊㄷ", "ㅁㅇㅅ", "   ")) {
                try {
                    log.info("[검색] \"{}\" → {}", input, productSearch.search(input));
                } catch (IllegalArgumentException e) {
                    // 빈 검색어는 Elasticsearch에 보내기 전에 막혀요.
                    log.info("[거절] \"{}\" → {}", input, e.getMessage());
                }
            }
        } finally {
            // 이번 실행에서 만든 인덱스만 지워요.
            index.delete();
            log.info("정리: 인덱스 {} 삭제", names.getProductIndex());
        }
    }
}
