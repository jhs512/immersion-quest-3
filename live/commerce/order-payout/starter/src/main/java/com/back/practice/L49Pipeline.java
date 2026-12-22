package com.back.practice;

import java.util.ArrayList;
import java.util.List;

// 49강. 배치 작업은 두 단계예요.
// collect: 기다린 후보를 정산서에 모아요. complete: 정산서에 모인 금액을 지급해요.
public class L49Pipeline {
    // TODO: 두 단계의 순서를 고치세요.
    public static List<String> steps() {
        return List.of("complete", "collect");
    }

    // 후보 금액들을 넣고 steps() 순서대로 돌린 뒤, 이번 실행에서 지급된 금액을 돌려줘요.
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
