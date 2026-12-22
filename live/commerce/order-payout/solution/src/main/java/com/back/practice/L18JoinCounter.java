package com.back.practice;

import com.back.shared.member.event.MemberJoinedEvent;
import org.springframework.stereotype.Component;
import org.springframework.transaction.event.TransactionalEventListener;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;

import static org.springframework.transaction.event.TransactionPhase.AFTER_COMMIT;

@Component
public class L18JoinCounter {
    private final List<String> usernames = new CopyOnWriteArrayList<>();

    // 18강. 가입 거래가 확정된 뒤에만 불려요. 취소된 가입은 오지 않아요.
    @TransactionalEventListener(phase = AFTER_COMMIT)
    public void handle(MemberJoinedEvent event) {
        usernames.add(event.getMember().getUsername());
    }

    public List<String> usernames() {
        return usernames;
    }
}
