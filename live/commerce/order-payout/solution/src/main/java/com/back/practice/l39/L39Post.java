package com.back.practice.l39;

public class L39Post {
    private final int id;
    private final String title;

    public L39Post(int id, String title) {
        this.id = id;
        this.title = title;
    }

    public int getId() {
        return id;
    }

    public String getTitle() {
        return title;
    }

    // 39강. 도메인이 자기 값을 DTO로 바꿔요. 공유 DTO는 도메인을 몰라도 돼요.
    public L39PostDto toDto() {
        return new L39PostDto(id, title);
    }
}
