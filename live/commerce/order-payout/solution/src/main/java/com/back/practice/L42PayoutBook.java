package com.back.practice;

import java.util.ArrayList;
import java.util.List;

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

    // 42강. 열린 정산서가 있으면 그걸 쓰고, 없을 때만 새로 열어요.
    public Sheet openSheetFor(String payee) {
        for (Sheet sheet : sheets) {
            if (sheet.payee.equals(payee) && !sheet.completed) return sheet;
        }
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
