package com.back.mq;

import com.back.practice.l17.L17BaseMember;
import com.back.practice.l17.L17CashMember;
import com.back.practice.l17.L17PostMember;
import org.junit.jupiter.api.Test;

import java.lang.reflect.Field;
import java.util.Arrays;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class S17Test {
    static List<String> fields(Class<?> type) {
        return Arrays.stream(type.getDeclaredFields()).filter(f -> !f.isSynthetic()).map(Field::getName).toList();
    }

    @Test
    void sharedColumnsMovedUp() {
        assertThat(L17PostMember.class.getSuperclass()).isEqualTo(L17BaseMember.class);
        assertThat(L17CashMember.class.getSuperclass()).isEqualTo(L17BaseMember.class);
        assertThat(fields(L17BaseMember.class)).contains("username", "nickname", "activityScore");
        assertThat(fields(L17PostMember.class)).as("글 쪽에는 자기 칸만").containsExactly("postCount");
        assertThat(fields(L17CashMember.class)).as("지갑 쪽에는 자기 칸만").containsExactly("balance");
    }
}
