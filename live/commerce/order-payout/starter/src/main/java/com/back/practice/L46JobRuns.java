package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

// 46강. Spring Batch는 실행할 때마다 기록 표에 남겨요.
// 작업 이름으로 지금까지 몇 번 실행됐는지 세요.
@Service
@RequiredArgsConstructor
public class L46JobRuns {
    private final JdbcTemplate jdbc;

    public long countExecutions(String jobName) {
        // TODO: BATCH_JOB_EXECUTION(e)와 BATCH_JOB_INSTANCE(i)를 e.job_instance_id = i.job_instance_id로 이으세요.
        // TODO: i.job_name = ? 인 실행 기록 수를 세세요.
        return 0;
    }
}
