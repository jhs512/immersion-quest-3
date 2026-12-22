package com.back.practice.l39;

// 39강. 글 쪽 도메인 객체예요.
// TODO: L39PostDto를 만드는 public L39PostDto toDto() 메서드를 여기에 두세요.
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
}
