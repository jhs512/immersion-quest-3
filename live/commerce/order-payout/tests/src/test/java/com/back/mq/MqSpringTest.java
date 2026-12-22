package com.back.mq;

import com.back.boundedContext.member.app.MemberFacade;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

import java.lang.reflect.Field;
import java.net.ServerSocket;
import java.util.Arrays;

// MQ 채점용 공통 바탕이에요. 실제 앱을 H2 메모리 DB와 빈 포트로 띄워요.
// 모든 채점 테스트가 같은 설정을 써서 한 JVM 안에서는 앱을 한 번만 띄워요.
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.DEFINED_PORT)
public abstract class MqSpringTest {
    static final int PORT = freePort();

    static int freePort() {
        try (ServerSocket socket = new ServerSocket(0)) {
            return socket.getLocalPort();
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }

    @DynamicPropertySource
    static void mqProperties(DynamicPropertyRegistry registry) {
        registry.add("server.port", () -> PORT);
        registry.add("spring.datasource.url", () -> "jdbc:h2:mem:mq" + PORT + ";MODE=MySQL;DB_CLOSE_DELAY=-1");
    }

    @Autowired
    protected JdbcTemplate jdbc;

    @Autowired
    protected MemberFacade memberFacade;

    @Autowired
    protected PlatformTransactionManager transactionManager;

    protected int join(String username) {
        return memberFacade.join(username, "1234", username).getData().getId();
    }

    protected long count(String sql, Object... args) {
        Long value = jdbc.queryForObject(sql, Long.class, args);
        return value == null ? 0 : value;
    }

    protected TransactionTemplate tx() {
        return new TransactionTemplate(transactionManager);
    }

    protected String baseUrl() {
        return "http://127.0.0.1:" + PORT;
    }

    static boolean hasFieldFromPackage(Class<?> type, String packagePrefix) {
        return Arrays.stream(type.getDeclaredFields())
                .map(Field::getType)
                .anyMatch(t -> t.getName().startsWith(packagePrefix));
    }

    static boolean hasFieldOfType(Class<?> type, Class<?> fieldType) {
        return Arrays.stream(type.getDeclaredFields()).anyMatch(f -> f.getType() == fieldType);
    }
}
