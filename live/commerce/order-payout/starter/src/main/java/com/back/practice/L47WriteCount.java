package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

// 47강. 실행 한 번이 실제로 쓴(write) 건수를 단계 기록에서 읽어요.
@Service
@RequiredArgsConstructor
public class L47WriteCount {
    private final JdbcTemplate jdbc;

    public long writeCountOf(long jobExecutionId) {
        // TODO: BATCH_STEP_EXECUTION에서 job_execution_id = ? 인 단계들의 write_count를 더하세요.
        // TODO: 기록이 없으면 0이 되도록 coalesce를 쓰세요.
        return 0;
    }
}
