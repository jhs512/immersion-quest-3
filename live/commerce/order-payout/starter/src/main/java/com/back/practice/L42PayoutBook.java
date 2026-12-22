package com.back.practice;

import java.util.ArrayList;
import java.util.List;

// 42강. 받는 사람마다 "열려 있는" 정산서는 하나예요. 지급이 끝나면 다음 정산서를 새로 열어요.
public class L42PayoutBook {
    public static class Sheet {
        public final String payee;
        public long amount;
        public boolean completed;

        public Sheet(String payee) {
            this.payee = payee;
        }
    }

    private final List<Sheet> sheets = new ArrayList<>();

    public Sheet openSheetFor(String payee) {
        // TODO: 같은 payee의 완료되지 않은 정산서가 있으면 새로 만들지 말고 그걸 돌려주세요.
        Sheet sheet = new Sheet(payee);
        sheets.add(sheet);
        return sheet;
    }

    public void complete(Sheet sheet) {
        sheet.completed = true;
    }

    public List<Sheet> sheets() {
        return sheets;
    }
}
