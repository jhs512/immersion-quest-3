package com.example.practice.search;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;

// 서버 없이 바로 돌릴 수 있는 초성 함수 확인이에요.
class InitialsTest {

    @Test
    void 공백을_빼고_초성만_모은다() {
        assertThat(Initials.extract("노트북 거치대")).isEqualTo("ㄴㅌㅂㄱㅊㄷ");
        assertThat(Initials.extract("마우스")).isEqualTo("ㅁㅇㅅ");
    }

    @Test
    void 자음만_있으면_초성_검색이다() {
        assertThat(Initials.isInitialsOnly("ㄴㅌㅂ")).isTrue();
        // 모음이 섞인 일반어는 이름 검색으로 가요.
        assertThat(Initials.isInitialsOnly("랩탑")).isFalse();
        assertThat(Initials.isInitialsOnly("")).isFalse();
    }
}
