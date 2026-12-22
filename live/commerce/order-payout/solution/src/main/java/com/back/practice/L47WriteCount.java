package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class L47WriteCount {
    private final JdbcTemplate jdbc;

    // 47강. 이번 실행(job_execution_id)의 단계들만 더해요. 표 전체 누적과 섞지 않아요.
    public long writeCountOf(long jobExecutionId) {
        Long sum = jdbc.queryForObject(
                "select coalesce(sum(write_count), 0) from BATCH_STEP_EXECUTION where job_execution_id = ?",
                Long.class, jobExecutionId);
        return sum == null ? 0 : sum;
    }
}
