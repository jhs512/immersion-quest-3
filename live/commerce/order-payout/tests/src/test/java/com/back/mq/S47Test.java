package com.back.mq;

import com.back.practice.L47WriteCount;
import org.junit.jupiter.api.Test;
import org.springframework.batch.core.job.Job;
import org.springframework.batch.core.job.JobExecution;
import org.springframework.batch.core.job.parameters.JobParametersBuilder;
import org.springframework.batch.core.launch.JobOperator;
import org.springframework.batch.core.step.StepExecution;
import org.springframework.beans.factory.annotation.Autowired;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class S47Test extends MqSpringTest {
    @Autowired
    L47WriteCount l47;
    @Autowired
    JobOperator jobOperator;
    @Autowired
    Job payoutCollectItemsAndCompletePayoutsJob;

    @Test
    void writeCountPerExecution() throws Exception {
        List<Long> written = jdbc.queryForList(
                "select job_execution_id from BATCH_STEP_EXECUTION group by job_execution_id having sum(write_count) > 0", Long.class);
        assertThat(written).as("앱을 켤 때 실행한 배치가 쓴 기록이 있어야 해요").isNotEmpty();
        for (long executionId : written) {
            assertThat(l47.writeCountOf(executionId)).as(executionId + "번 실행의 write_count 합")
                    .isEqualTo(count("select sum(write_count) from BATCH_STEP_EXECUTION where job_execution_id = ?", executionId));
        }

        JobExecution execution = jobOperator.start(payoutCollectItemsAndCompletePayoutsJob,
                new JobParametersBuilder().addString("mqRun", "s47-" + System.nanoTime()).toJobParameters());
        long expected = execution.getStepExecutions().stream().mapToLong(StepExecution::getWriteCount).sum();
        assertThat(l47.writeCountOf(execution.getId())).as("방금 실행의 건수는 누적과 따로").isEqualTo(expected);
        assertThat(l47.writeCountOf(-1)).as("기록이 없으면 0").isZero();
    }
}
