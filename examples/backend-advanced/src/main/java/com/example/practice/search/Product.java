package com.example.practice.search;

import org.springframework.data.annotation.Id;
import org.springframework.data.elasticsearch.annotations.Document;
import org.springframework.data.elasticsearch.annotations.Mapping;
import org.springframework.data.elasticsearch.annotations.Setting;

// 상품 카드 한 장이에요. name과 initials가 필드예요.
// 인덱스 이름은 실행마다 새로 만들어요(실습 전용 격리).
@Document(indexName = "#{@practiceNames.productIndex}", createIndex = false)
// 분석기(공백 분석기, 동의어 분석기)는 product-settings.json에 있어요.
@Setting(settingPath = "/es/product-settings.json")
// name은 text, initials는 keyword로 저장해요. product-mapping.json을 보세요.
@Mapping(mappingPath = "/es/product-mapping.json")
public class Product {

    @Id
    private String id;

    // 원래 이름. match로 찾고 동의어가 적용돼요.
    private String name;

    // 공백을 뺀 초성 문자열. prefix로 앞부분을 비교해요.
    private String initials;

    public Product() {
    }

    public Product(String id, String name) {
        this.id = id;
        this.name = name;
        // 저장하기 전에 준비 함수로 초성을 만들어 둬요.
        this.initials = Initials.extract(name);
    }

    public String getId() {
        return id;
    }

    public String getName() {
        return name;
    }

    public String getInitials() {
        return initials;
    }

    @Override
    public String toString() {
        return id + "번 " + name + " (" + initials + ")";
    }
}
