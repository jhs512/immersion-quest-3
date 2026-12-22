package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class L46JobRuns {
    private final JdbcTemplate jdbc;

    // 46강. 작업 이름은 인스턴스 표에, 실행 한 번은 실행 표에 한 줄씩 남아요.
    public long countExecutions(String jobName) {
        Long count = jdbc.queryForObject(
                "select count(*) from BATCH_JOB_EXECUTION e join BATCH_JOB_INSTANCE i on e.job_instance_id = i.job_instance_id where i.job_name = ?",
                Long.class, jobName);
        return count == null ? 0 : count;
    }
}
