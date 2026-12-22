package com.back.practice;

import java.util.ArrayList;
import java.util.List;

public class L49Pipeline {
    // 49강. 먼저 모으고(collect) 그다음 지급(complete)해요.
    // 거꾸로 두면 지급 단계가 빈 정산서를 보고 끝나요.
    public static List<String> steps() {
        return List.of("collect", "complete");
    }

    public static long run(List<Long> candidateAmounts) {
        List<Long> waiting = new ArrayList<>(candidateAmounts);
        long collected = 0;
        long paid = 0;

        for (String step : steps()) {
            if (step.equals("collect")) {
                for (long amount : waiting) collected += amount;
                waiting.clear();
            }
            if (step.equals("complete")) {
                paid += collected;
                collected = 0;
            }
        }

        return paid;
    }
}
