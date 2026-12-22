package com.back.mq;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.core.env.Environment;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;

import static org.assertj.core.api.Assertions.assertThat;

class S29Test extends MqSpringTest {
    @Autowired
    Environment env;

    @Test
    void policyChangedOnlyInConfig() throws Exception {
        assertThat(env.getProperty("custom.member.password.changeDays")).as("application.yml의 값").isEqualTo("60");
        HttpResponse<String> response = HttpClient.newHttpClient().send(
                HttpRequest.newBuilder(URI.create(baseUrl() + "/api/v1/member/members/randomSecureTip")).GET().build(),
                HttpResponse.BodyHandlers.ofString());
        assertThat(response.statusCode()).isEqualTo(200);
        assertThat(response.body()).as("실제 API 응답").contains("60일").doesNotContain("90일");
    }
}
