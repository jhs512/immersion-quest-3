# 라이브러리 묶음과 Spring 실행 방식

`java_libraries` 문제는 `"libraries": ["spring-boot-web"]`처럼 앱이 고정한 묶음 이름만 고른다. 수업은 URL·버전·해시를 줄 수 없다. 묶음 표는 `src/library_sets.rs`, Spring 묶음 표는 `tools/library_sets/resolve.py`가 만든 `src/library_sets/spring.rs`다(이슈 #22).

## 묶음

Spring Boot **4.2.0**(2026-11-19 GA). 공식 문서(docs.spring.io/spring-boot/4.2/system-requirements.html): 「requires at least Java 17 and is compatible with versions up to and including Java 27」. Spring Framework 7.1.0, Tomcat 11.0.27, Hibernate 7.4.15, Jackson 3.1.8.

| 이름 | 내용 | jar 수 | 크기 | 실행 |
| --- | --- | --- | --- | --- |
| `h2` | H2 2.4.240 | 1 | 2.7 MB | 소스 실행기 |
| `postgresql-jdbc` | PostgreSQL JDBC 42.7.13 | 1 | 1.2 MB | 소스 실행기 |
| `mysql-connector-j` | MySQL Connector/J 26.10.0 | 1 | 2.6 MB | 소스 실행기 |
| `spring-context` | DI 컨테이너만(웹 없음) | 9 | 5.4 MB | 컴파일 |
| `spring-boot-web` | Boot·Spring MVC·내장 Tomcat·Jackson·Bean Validation | 45 | 21.6 MB | 컴파일 |
| `spring-boot-jpa` | Boot·Data JPA·Hibernate·HikariCP·H2 2.4.240(웹 없음) | 55 | 41.7 MB | 컴파일 |
| `spring-boot-security` | Boot·Spring Security(웹 없음, `spring-boot-web`과 함께 씀) | 28 | 15.3 MB | 컴파일 |
| `spring-websocket` | Boot·Spring MVC·WebSocket·STOMP 메시징 | 43 | 21.0 MB | 컴파일 |

- 한 문제에 묶음을 4개까지 함께 쓴다. 묶음끼리 같은 jar는 한 번만 올라가고, 같은 artifact의 두 버전이 한 클래스 경로에 오르지 않는다(단위 시험 `sets_can_be_combined_without_two_versions_of_one_artifact`).
- 첫 실행 때 Maven Central에서 받아 SHA-256을 대조한 뒤 앱 데이터의 `course-tools/`에 둔다. 해시가 다르면 저장하지 않고 실행을 거부한다. 캐시가 있으면 네트워크 없이 실행된다.
- 묶음을 바꾸려면 `resolve.py`의 `BOOT`·`SETS`를 고치고 `python tools/library_sets/resolve.py --maven <mvn>`으로 다시 만든 뒤 탐침을 돌린다.

## 컴파일 실행(Spring 묶음)

컴포넌트 스캔은 디스크의 `.class` 리소스를 읽는다. 소스 실행기(`java Main.java`)는 클래스를 메모리에만 두므로 스캔이 학습자 클래스를 찾지 못한다(탐침 `spring_context_scans_compiled_components`의 대조군). 그래서 `spring-` 묶음이 있으면:

1. 실행마다 새 폴더에 준비 파일(`task.files`)과 `Main.java`를 쓰고 같은 JDK 25의 `javac --release 25 -parameters -proc:none -d .mq-runtime/classes`로 컴파일한다. 넘기는 소스는 `Main.java`, 준비 파일 중 `.java`로 끝나는 것 전부, 파일 검사용 계약 클래스다(`-sourcepath`는 쓰지 않는다: 아무도 이름을 부르지 않는 `@Component`도 스캔되려면 컴파일돼야 하기 때문).
2. `java -cp classes:jars -Xmx256m -XX:TieredStopAtLevel=1 -XX:+UseSerialGC <패키지>.Main`으로 실행한다.
3. 시스템 속성: `server.port=0`, `server.address=127.0.0.1`(루프백 자동 배정, 8080 같은 고정 포트를 쓰지 않음), `spring.main.banner-mode=off`, Boot 로그는 stderr로(채점하는 stdout에는 프로그램이 출력한 것만).
4. 시간 제한 60초(컴파일 별도 60초). 넘으면 「컨텍스트를 닫았는지」 안내한다.

수업 작성 규칙:

- 클래스를 여러 파일로 나눌 때는 준비 파일에 `app/Memo.java`처럼 패키지 경로대로 두고 `public` 클래스로 쓴다. 준비 파일의 `.java`는 모두 컴파일되고 스캔 대상이다(탐침 `spring_context_compiles_prepared_java_files`). 학습자가 고치는 답안은 `Main.java` 하나다. 소스 실행기 묶음(`h2`, `postgresql-jdbc`, `mysql-connector-j`)은 지금처럼 `Main.java`만 실행하므로 다른 `.java` 준비 파일은 쓰지 않는다.
- `Main.java` 첫 줄에 `package app;`처럼 패키지를 둔다. 기본 패키지의 `@SpringBootApplication`·`@ComponentScan`은 모든 jar를 훑어 실패한다.
- `try (var context = SpringApplication.run(Main.class, args)) { ... }`로 컨텍스트를 닫는다. 닫지 않으면 내장 서버가 남아 시간 제한에 걸린다(이 실패 자체가 「조심하세요」 소재다).
- 실제 포트는 `context.getEnvironment().getProperty("local.server.port")`로 읽고, 같은 JVM에서 `java.net.http.HttpClient`로 `http://127.0.0.1:<포트>`에 요청해 결과를 출력한다.
- 출력 비교 채점(`tests`)은 기존 `java_libraries`와 같다. Docker 실습은 아직 Spring 묶음을 쓰지 못한다(랩 스크립트가 소스 실행기로 Java를 띄움).

## 측정(탐침, Windows 11·Temurin 25.0.3, 2026-12-06)

`cargo test --lib library_sets::probes -- --ignored --nocapture --test-threads=1`. 시간은 채점 한 번(컴파일+기동+요청, 사례 수만큼 반복)의 벽시계 시간, 힙은 JVM 힙 풀 최대 사용량 합계.

| 탐침 | 묶음 | 사례 | 시간 | 최대 힙 |
| --- | --- | --- | --- | --- |
| DI 스캔 | `spring-context` | 2 | 2.1 s | 32 MB |
| REST·JSON·검증 | `spring-boot-web` | 1 | 3.0 s | 91 MB |
| 저장소·H2 | `spring-boot-jpa` | 2 | 8.5–10.2 s | 98 MB |
| 인증 401 | `spring-boot-web` + `spring-boot-security` | 1 | 3.1–5.1 s | 92 MB |
| WebSocket 메아리 | `spring-websocket` | 1 | 3.1 s | 91 MB |
| 드라이버 등록 | `mysql-connector-j` | 1 | 0.7 s | – |

- 첫 실행(빈 캐시) `spring-boot-web`+`spring-boot-security` 51개 jar 25 MB 다운로드 포함 6.6 s. 같은 캐시로 네트워크를 막고 다시 실행해도 통과, 빈 캐시에 네트워크를 막으면 「라이브러리 …를 준비하지 못했어요」로 거부.
- 힙 한도 256 MB는 측정 최대치(98 MB)의 2.6배. 시간 제한 60초는 가장 느린 JPA 사례(약 5 s)의 10배 이상.
- CI(`.github/workflows/library-sets-runtime.yml`, 실행 47627490271, 첫 실행과 캐시 재실행 두 번)의 정답 채점: windows-latest JPA 11.5–15.2 s·97 MB, web 4.7 s·91 MB / macos-15(arm64) JPA 9.3–9.4 s·55 MB, web 3.0 s·50 MB / ubuntu-24.04 JPA 9.7–15.6 s·96 MB, web 4.0 s·89 MB. 세 플랫폼 모두 정답 통과·오답 거절·대안 통과, 컨텍스트 미종료는 61–63 s에 시간 초과 안내.

## 옛 앱과 게시

- 앱이 모르는 묶음 이름이 든 과정은 후보 전체가 거부되고 설치된 과정이 그대로 남는다(`tests/content_updates.rs` `a_course_naming_an_unknown_library_set_keeps_the_installed_course`). 가짜 수업은 보이지 않지만, 새 수업도 보이지 않는다.
- 그래서 새 묶음을 쓰는 수업은 그 묶음을 고정한 **공개 앱 릴리스 뒤에** 게시한다. 게시 도구는 `tools/library_sets/support.py`의 `require_release_supports(tag, names)`로 릴리스가 공개·안정판이고 두 설치 파일이 있으며 그 태그의 `src/library_sets.rs`가 모든 묶음을 고정하는지 확인한다.
- 공용 게시 함수 두 곳(`tools/publish-redesigned-courses.py`의 `publish_file`, `tools/publish-principles-course.py`의 `publish`)은 `lesson.json`을 쓰기 전에 `require_publishable`로 **최신 공개 릴리스**가 그 수업의 묶음을 모두 고정했는지 확인하고, 아니면 아무것도 쓰지 않고 멈춘다. 이 두 함수를 거치지 않고 `contents/lesson.json`에 직접 PUT하는 기존 개정 도구(`publish-backend-course`, `publish-certification-foundations`, `publish-coding-conversions`, `publish-coding-remaining`, `publish-coding-trace-reset`, `publish-docker-terminal`, `publish-final-challenges`, `publish-java-values-narration`, `publish-narration-audit`, `publish-sql-task-copy` 등)에는 게이트가 없다. 새 묶음 수업은 공용 함수로 게시하고, 직접 PUT 도구로 묶음을 더하려면 그 도구에도 `require_publishable`을 먼저 넣는다.
- 릴리스 노트에는 `python3 tools/library_sets/support.py --notes`가 만든 지원 묶음 줄이 들어간다.
- 같은 게이트가 수업 형식(`schema_version`)도 본다. 형식 4(클라우드 실습)까지가 기준선(`SCHEMA_BASELINE`)이고, 그보다 새 형식은 최신 공개 릴리스의 `src/repository_course.rs`가 그 형식을 받아들일 때(`matches!(self.schema_version,…)`)만 게시한다. 형식 5는 페이지와 API를 두 루프백 출처로 띄우는 `web` 실습(과제의 `web_api`, `assets/web-runner.cjs`)이다. 2026-12-07 `cors-origins`(#31 수업 B)로 확인: v0.1.0-build.203에서는 `v0.1.0-build.203 does not accept lesson schema 5`로 멈춘다. 옛 앱은 형식 5 수업을 열지 않고 거절한다(`tests/web_api_lesson_schema.rs`).
