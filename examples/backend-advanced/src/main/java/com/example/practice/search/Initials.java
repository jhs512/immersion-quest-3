package com.example.practice.search;

// 한글 상품명에서 초성(첫 자음)만 꺼내는 준비 함수예요.
public final class Initials {

    // 한글 글자 순서대로 놓인 초성 19개예요.
    private static final char[] CHOSEONG = {
            'ㄱ', 'ㄲ', 'ㄴ', 'ㄷ', 'ㄸ', 'ㄹ', 'ㅁ', 'ㅂ', 'ㅃ', 'ㅅ',
            'ㅆ', 'ㅇ', 'ㅈ', 'ㅉ', 'ㅊ', 'ㅋ', 'ㅌ', 'ㅍ', 'ㅎ'
    };

    // 완성형 한글의 처음(가)과 끝(힣)이에요.
    private static final char FIRST = '가';
    private static final char LAST = '힣';

    // 초성 하나에 딸린 글자 수예요. 중성 21개 × 종성 28개 = 588이에요.
    private static final int PER_CHOSEONG = 21 * 28;

    private Initials() {
    }

    // "노트북 거치대" → "ㄴㅌㅂㄱㅊㄷ"
    public static String extract(String name) {
        StringBuilder out = new StringBuilder();
        for (char c : name.toCharArray()) {
            // 공백은 빼요. 그래야 ㄴㅌㅂㄱ처럼 단어를 넘어 앞부분을 비교할 수 있어요.
            if (Character.isWhitespace(c)) {
                continue;
            }
            if (c >= FIRST && c <= LAST) {
                // 가부터 몇 번째 글자인지 구해 588로 나누면 초성 번호예요.
                out.append(CHOSEONG[(c - FIRST) / PER_CHOSEONG]);
            } else {
                // 한글이 아닌 글자(영문·숫자)는 그대로 둬요.
                out.append(c);
            }
        }
        return out.toString();
    }

    // 입력이 ㄱ~ㅎ 자음으로만 되어 있으면 초성 검색으로 봐요.
    public static boolean isInitialsOnly(String text) {
        if (text.isEmpty()) {
            return false;
        }
        for (char c : text.toCharArray()) {
            // 'ㄱ'(0x3131)부터 'ㅎ'(0x314E)까지가 자음이에요.
            if (c < 'ㄱ' || c > 'ㅎ') {
                return false;
            }
        }
        return true;
    }
}
