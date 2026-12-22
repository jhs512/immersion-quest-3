package com.back.mq;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class S23Test extends MqSpringTest {
    @Test
    void pointMemberFromJoinEvent() {
        assertThat(count("select count(*) from PRACTICE_POINT_MEMBER where id = 4 and username = 'user1'"))
                .as("앱을 켤 때 가입한 user1도 포인트 쪽에 있어야 해요").isEqualTo(1);
        int id = join("t23");
        assertThat(count("select count(*) from PRACTICE_POINT_MEMBER where id = ? and username = 't23' and nickname = 't23'", id))
                .as("새 가입자도 원본 번호 그대로 복사돼요").isEqualTo(1);
        tx().executeWithoutResult(status -> {
            join("t23r");
            status.setRollbackOnly();
        });
        assertThat(count("select count(*) from PRACTICE_POINT_MEMBER where username = 't23r'"))
                .as("취소된 가입은 복사하지 않아요").isZero();
    }
}
