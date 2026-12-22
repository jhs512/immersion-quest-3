package com.back.mq;

import com.back.boundedContext.member.app.MemberGetRandomSecureTipUseCase;
import com.back.boundedContext.member.domain.MemberPolicy;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import static org.assertj.core.api.Assertions.assertThat;

class S10Test extends MqSpringTest {
    @Autowired
    MemberPolicy policy;
    @Autowired
    MemberGetRandomSecureTipUseCase useCase;

    @Test
    void tipFollowsPolicy() {
        int original = policy.getNeedToChangePasswordDays();
        assertThat(useCase.getRandomSecureTip()).contains(original + "일");
        try {
            policy.setPasswordChangeDays(45);
            assertThat(useCase.getRandomSecureTip()).as("정책 값만 바꿔도 팁이 따라와야 해요").contains("45일");
        } finally {
            policy.setPasswordChangeDays(original);
        }
    }
}
