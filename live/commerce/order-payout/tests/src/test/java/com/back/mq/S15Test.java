package com.back.mq;

import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class S15Test extends MqSpringTest {
    @Test
    void emptyTableExists() {
        assertThat(count("select count(*) from INFORMATION_SCHEMA.TABLES where TABLE_NAME = 'PRACTICE_L15_NOTE'"))
                .as("PRACTICE_L15_NOTE 표가 H2에 생겨야 해요").isEqualTo(1);
        List<String> columns = jdbc.queryForList(
                "select COLUMN_NAME from INFORMATION_SCHEMA.COLUMNS where TABLE_NAME = 'PRACTICE_L15_NOTE'", String.class);
        assertThat(columns).contains("ID", "CONTENT");
        assertThat(count("select count(*) from PRACTICE_L15_NOTE")).as("표는 있지만 데이터는 아직 없어요").isZero();
        jdbc.update("insert into PRACTICE_L15_NOTE (content) values ('첫 메모')");
        assertThat(count("select count(*) from PRACTICE_L15_NOTE")).as("번호는 DB가 매겨요(IDENTITY)").isEqualTo(1);
        jdbc.update("delete from PRACTICE_L15_NOTE");
    }
}
