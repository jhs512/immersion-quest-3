package com.back.practice.l39;

// 39강. 여러 모듈이 함께 쓰는 공유 DTO예요.
// 지금은 공유 코드가 글 도메인(L39Post)을 알고 있어요.
// TODO: from 메서드를 지우고, 변환은 L39Post.toDto()가 맡게 하세요.
public record L39PostDto(int id, String title) {
    public static L39PostDto from(L39Post post) {
        return new L39PostDto(post.getId(), post.getTitle());
    }
}
