package com.back.boundedContext.member.app;

import com.back.boundedContext.member.domain.MemberPolicy;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class MemberGetRandomSecureTipUseCase {
    private final MemberPolicy memberPolicy;

    public String getRandomSecureTip() {
        // 10강. 숫자 90이 여기와 application.yml 두 곳에 따로 있어요.
        // TODO: memberPolicy.getNeedToChangePasswordDays()에서 읽도록 바꾸세요.
        return "비밀번호의 유효기간은 %d일 입니다."
                .formatted(90);
    }
}
