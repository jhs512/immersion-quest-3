package com.back.mq;

import com.back.global.exception.DomainException;
import com.back.shared.market.out.TossPaymentsService;
import org.junit.jupiter.api.Test;
import org.springframework.aop.support.AopUtils;
import org.springframework.aop.framework.Advised;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.core.env.Environment;

import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.util.Arrays;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class S37Test extends MqSpringTest {
    @Autowired
    Environment env;
    @Autowired
    TossPaymentsService bean;

    @Test
    void practiceKeyComesFromConfig() throws Exception {
        assertThat(env.getProperty("custom.payment.practiceKey")).as("application.yml의 custom.payment.practiceKey").isEqualTo("practice-ok");
        Object target = AopUtils.isAopProxy(bean) ? ((Advised) bean).getTargetSource().getTarget() : bean;
        List<Field> keyFields = Arrays.stream(TossPaymentsService.class.getDeclaredFields())
                .filter(f -> f.getType() == String.class && !Modifier.isStatic(f.getModifiers()))
                .toList();
        assertThat(keyFields).as("설정 값을 담을 String 필드").hasSize(1);
        Field field = keyFields.get(0);
        field.setAccessible(true);
        Object original = field.get(target);
        assertThat(original).isEqualTo("practice-ok");
        try {
            field.set(target, "mq-other-key");
            assertThat(bean.confirmCardPayment("mq-other-key", "order-1-x", 100)).containsEntry("status", "DONE");
            assertThatThrownBy(() -> bean.confirmCardPayment("practice-ok", "order-1-x", 100))
                    .as("코드에 키가 박혀 있으면 안 돼요").isInstanceOf(DomainException.class);
        } finally {
            field.set(target, original);
        }
    }
}
