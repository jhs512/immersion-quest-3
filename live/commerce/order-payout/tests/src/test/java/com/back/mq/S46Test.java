package com.back.mq;

import com.back.practice.L46JobRuns;
import org.junit.jupiter.api.Test;
import org.springframework.batch.core.job.Job;
import org.springframework.batch.core.job.parameters.JobParametersBuilder;
import org.springframework.batch.core.launch.JobOperator;
import org.springframework.beans.factory.annotation.Autowired;

import static org.assertj.core.api.Assertions.assertThat;

class S46Test extends MqSpringTest {
    static final String JOB = "payoutCollectItemsAndCompletePayoutsJob";

    @Autowired
    L46JobRuns l46;
    @Autowired
    JobOperator jobOperator;
    @Autowired
    Job payoutCollectItemsAndCompletePayoutsJob;

    @Test
    void eachRunLeavesRecord() throws Exception {
        long before = l46.countExecutions(JOB);
        assertThat(before).as("앱을 켤 때 한 번 실행했어요(H2 기준)").isEqualTo(
                count("select count(*) from BATCH_JOB_EXECUTION e join BATCH_JOB_INSTANCE i on e.job_instance_id = i.job_instance_id where i.job_name = ?", JOB));
        assertThat(before).isPositive();
        jobOperator.start(payoutCollectItemsAndCompletePayoutsJob,
                new JobParametersBuilder().addString("mqRun", "s46-" + System.nanoTime()).toJobParameters());
        assertThat(l46.countExecutions(JOB)).as("실행 한 번 = 기록 한 줄").isEqualTo(before + 1);
        assertThat(l46.countExecutions("noSuchJob")).isZero();
    }
}
