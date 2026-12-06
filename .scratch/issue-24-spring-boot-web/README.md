# 이슈 #24 Spring Boot 첫 앱(응답 하나·검증·오류·필터) — 검증 근거

상위: #10 분할 계획(PR #20의 `.scratch/issue-10-backlog-split/`). 2026-12-06 오너 위임 결정으로 사람 검토 없이 진행했다. 옛 초안은 원본이 없어 새로 작성했다. 선수 수업 spring-di(#23, PR #44)의 브랜치 위에서 만들었다.

## 수업

| 키 | 제목 | 스텝 | 런타임 |
| --- | --- | --- | --- |
| `spring-boot-first` | Spring Boot · 요청 하나에 응답 하나 | 6 (마지막은 도전) | 전부 `java_libraries` + `spring-boot-web`(컴파일 실행) |
| `spring-rest-validation` | 입력 검증과 오류 응답 · 잘못된 요청을 일관되게 거절해요 | 8 (마지막은 도전) | 전부 `java_libraries` + `spring-boot-web` |

- 원본 모듈: `tools/principles_lessons/p2_spring_boot_first.py`, `p3_spring_rest_validation.py`, 공용 검사 코드 `spring_web_common.py`. `make.py`의 `MODULES`·`LATER_ORDER`에 더했다(principles-runtime CI가 실제 엔진으로 검증).
- 후보 키 `http-filter-flow`(필터)는 별도 수업으로 만들지 않고 `spring-rest-validation`의 마지막 단원 「필터로 요청 흐름 보기」에 넣었다(이슈 규모 「2수업」).
- 채점: Main.java 아래의 검사 코드(`Check`, 학생은 고치지 않음)가 같은 JVM에서 `java.net.http.HttpClient`로 실행 환경이 준 자동 배정 포트(`server.port=0`, `127.0.0.1`)에 실제 HTTP 요청을 보내고 `상태 코드 Content-Type 본문`을 한 줄로 출력한다. 스프링 부트 기본 오류 본문의 `timestamp`만 `…`로 가린다. 출력 비교로 상태 코드·헤더·본문을 모두 판정한다.
- 고정 포트 답 거절: 1스텝 시작 코드(`int port = 8080;`)는 `ConnectException`으로 실패하고, 서버까지 `--server.port=8080`으로 고정한 오답은 `server.port=8080` 줄이 달라 거절된다.
- 흐름 A: 고정 포트 → 실제 포트(1) → `@GetMapping` 연결, POST로 연결하면 405(2) → `@PathVariable`(3) → 없는 번호의 200 빈 본문을 `ResponseEntity` 404로(4) → 글자 대신 record로 JSON과 `application/json`(5) → 도전: 경로 변수 이름 불일치 500 + null 제목 200(6).
- 흐름 B: 본문을 String 대신 레코드 DTO로(1) → 직접 던진 예외의 500을 `@Valid`의 400으로(2) → `@Size(max = 20)` 추가(3) → `@RestControllerAdvice`의 검증 처리기에 `@ExceptionHandler`·`@ResponseStatus`로 404와 같은 `{"code","message"}` 본문(4) → `FieldError`의 필드 이름·메시지(5) → 필터의 `chain.doFilter`(6) → 필터에서 403을 쓰고 `return`(7, Security 필터 체인 예고) → 도전: 필터 넘기기 + 검증 오류 상태 코드(8).
- 필터·컨트롤러 출력 줄은 응답이 나가기 전에 찍히므로 검사 코드의 응답 줄보다 항상 먼저 나온다(순서가 정해져 있음). 응답 뒤에 출력하는 구성(경쟁 상태)은 쓰지 않았다.
- 학생 수정은 스텝마다 1~3줄(PRD 검증기가 강제). DB 없음. 코드 흐름 보기는 쓰지 않는다(`java_libraries`는 추적 불가, 원칙 10).
- 자리: 웹서버 세 수업(`web-name-routing`) 뒤, `sql-first` 앞. 선수: A는 `spring-di`·`network-endpoints`·`network-http`, B는 `spring-boot-first`. 분류 `spring`. 기존 수업의 상대 순서는 바뀌지 않는다.

## 실제 채점기 검증 (`cargo run --example validate_redesigned_lesson`, Windows 11 · Temurin 25.0.3)

| 키 | lesson sha256 | 스텝 | 거절 오답 | 통과 대안 정답 | 시간 |
| --- | --- | --- | --- | --- | --- |
| spring-boot-first | `475c46d5836b…` | 6 | 7 | 8 | 254s |
| spring-rest-validation | `834e22844fde…` | 8 | 9 | 8 | 296s |

결과 파일: `evidence/*.validate.json`(`passed: true`). 시작 코드는 모든 스텝에서 실패하고 정답은 통과한다. 해설의 run 출력은 기록된 실제 출력과 일치한다(A 1스텝 첫 실행은 `expect_error: ConnectException`).

이슈에 적힌 오개념·완료 기준의 오답은 실제 실행에서 거절된다.

- 고정 포트: A1 시작 코드(8080, 연결 거부), A1 오답(`--server.port=8080` + 8080, `server.port=8080`).
- 검증 실패가 500: B2 시작 코드(직접 던진 `IllegalArgumentException` → 500). 제약만 적고 `@Valid`가 없으면 저절로 검사된다는 오개념: B2 오답(빈 제목이 200으로 저장).
- 헤더 판정: A5 오답(JSON 모양 글자를 String으로 → 본문은 같아도 `text/plain`), B4 오답(`@ResponseStatus` 없이 오류 본문이 200), B7 오답(403을 쓰기 전에 return → 200 빈 본문).

그 밖의 거절: POST로 연결(A2, 405), `memos.get(1)` 유지(A3), 「없는 메모예요」를 200으로(A4), 도전의 한쪽만 고침(A6 두 가지, B8 두 가지), substring으로 본문 자르기(B1), `@Max(20)`(B3), 메시지 고정(B5), 필터 `@Component` 제거(B6).
대안 정답: `WebServerApplicationContext` 포트·`getProperty(…, Integer.class)`(A1), `@RequestMapping`(A2), `@PathVariable("id")`(A3, A6), `ResponseEntity.of(Optional)`·`status(404)`(A4), `ok().body(…)`(A5), 매개변수 이름(B1), 남은 직접 검사(B2), `@Size(min = 1, …)`(B3), `ResponseEntity.badRequest()`(B4), `e.getFieldError()`(B5), try로 감싼 `chain.doFilter`(B6), `else`로 나눈 넘기기(B7), 애너테이션 순서(B8).

## 해설 재생 (`tools/principles_lessons/record.py`)

`replay_lesson_outputs`로 재생했다(`evidence/*.replay.json`): A 6스텝·15답안, B 8스텝·17답안, 문제 없음. 기록은 `tools/principles_lessons/recorded/*.json`이다. 해설의 결과 문장(「server.port는 0이에요」, 「9번은 없는데 200이에요」, 「1번도 9번도 500」, 「title은 null」, 「공백 제목은 500」, 「21자 제목이 200으로 저장됐어요」, 「필터 줄만 나오고 응답은 200 본문 없음」, 「응답은 403인데 컨트롤러가 삭제를 했어요」 등)은 녹화된 실제 출력과 한 줄씩 대조했다.

말하는 문장은 45자 이내로 맞췄다. 「조심하세요」 14개는 스텝마다 다르고, 각각 기록된 오답과 연결해 `narration-review.json`에 작성자 문맥 검토로 남겼다(사람 검토 아님).

## 회귀 검사 (로컬, Windows 11 · Temurin 25.0.3)

- `cargo test --test lesson_registry --test backend_journeys --test bundled_courses --test content_updates --test code_flow_policy`, `--lib course_authoring_tests`, `--lib library_sets`: 모두 통과. 개수(자바 과정 65→67, 등록 수업 119→121, 스텝 1171→1185)를 갱신했다.
- `python tools/test_lesson_registry.py`, `test_narration_openings.py`, `test_narration_review.py`, `python tools/build-kpc-course.py`: 통과.
