package com.back.mq;

import com.back.practice.L42PayoutBook;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class S42Test {
    @Test
    void oneOpenSheetPerPayee() {
        L42PayoutBook book = new L42PayoutBook();
        L42PayoutBook.Sheet first = book.openSheetFor("user1");
        assertThat(book.openSheetFor("user1")).as("열린 정산서를 다시 써요").isSameAs(first);
        book.openSheetFor("user2");
        assertThat(book.sheets()).hasSize(2);
        book.complete(first);
        L42PayoutBook.Sheet next = book.openSheetFor("user1");
        assertThat(next).as("지급이 끝나면 새 정산서").isNotSameAs(first);
        assertThat(book.sheets()).hasSize(3);
    }
}
