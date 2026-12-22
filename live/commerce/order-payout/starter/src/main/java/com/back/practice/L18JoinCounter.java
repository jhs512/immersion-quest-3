package com.back.practice;

import com.back.shared.member.event.MemberJoinedEvent;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;

// 18강. 가입 소식을 받아 이름을 기록해요.
// 가입 거래가 취소되면 기록하면 안 돼요.
@Component
public class L18JoinCounter {
    private final List<String> usernames = new CopyOnWriteArrayList<>();

    // TODO: 가입 거래가 확정(commit)된 뒤에만 불리도록 어노테이션을 붙이세요.
    public void handle(MemberJoinedEvent event) {
        usernames.add(event.getMember().getUsername());
    }

    public List<String> usernames() {
        return usernames;
    }
}
