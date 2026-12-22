package com.back.practice;

import lombok.Getter;
import lombok.NoArgsConstructor;

// 15강. 데이터를 넣기 전에 빈 표부터 만들어요.
// TODO: 이 클래스를 JPA 엔티티로 만들어 PRACTICE_L15_NOTE 표가 생기게 하세요.
// TODO: id에는 @Id와 @GeneratedValue(strategy = GenerationType.IDENTITY)를 붙이세요.
@Getter
@NoArgsConstructor
public class L15Note {
    private int id;
    private String content;
}
