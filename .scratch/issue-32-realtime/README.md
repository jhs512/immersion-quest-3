# 이슈 #32 실시간 통신 · SSE와 WebSocket·STOMP — 검증 근거

부모 #10의 분할 이슈. 오너 결정으로 WebRTC는 뺐고, SSE와 WebSocket/STOMP만 다룬다. 사람이 문제 내용을 개별 검토했다고 주장하지 않는다(2026-12-06 위임 결정, 검증은 실제 실행 근거).

## 수업

| 키 | 실행 | 위치(공개 과정) | 스텝 | 도전 |
| --- | --- | --- | --- | --- |
| `sse-reconnect` | `java` (JDK HttpServer·HttpClient, 묶음 없음) | `http-reuse-cache` 바로 뒤 | 6 | 번호로 중복은 버리고 빠짐은 알리기 |
| `websocket-basics` | `java_libraries` + `spring-websocket` | `spring-rest-validation` 바로 뒤 | 5 | 입장·퇴장 알림 |
| `stomp-destinations` | `java_libraries` + `spring-websocket` | `websocket-basics` 바로 뒤 | 5 | 공지 권한 + /topic 직접 보내기 막기 |

- SSE: Content-Type `text/event-stream` → 빈 줄로 이벤트 끝 → 끊기면 재연결 → `Last-Event-ID` 헤더 → 마지막 번호 다음부터 재전송 → (도전) 서버가 최근 2개를 다시 보내도 번호로 중복·빠짐 판정.
- WebSocket: 메아리 → 연결별 상태(세션 attributes) → 열린 연결 명단으로 방송 → 닫힌 연결을 명단에서 빼기(닫힌 세션에 보내면 보낸 사람이 1011로 닫힘) → (도전) 입장 알림 대상과 퇴장 처리 순서.
- STOMP: 브로커 앞부분(`/queue`→`/topic`) → `/app` 애플리케이션 목적지 → `@SendTo("/topic/room/{room}")` 목적지 변수 → `ChannelInterceptor.preSend`에서 SEND이면서 `/topic/`인 프레임만 `MessageDeliveryException`으로 막기(ERROR 프레임 + 1002) → (도전) CONNECT 때 passcode로 찾아 세션에 둔 역할로 공지 권한, `/topic/chat`만 막던 검사를 `/topic/` 전체로. Spring Security(#27, 공개 전)는 범위 밖.

출력이 늘 같게 만든 방법: 준비 파일 `app/Check.java`의 raw-socket 웹소켓 클라이언트가 글을 보낼 때마다 ping의 pong을 기다리고, 끊을 때 TCP EOF까지 기다린다(톰캣은 Close 답을 `afterConnectionClosed`보다 먼저 보내서 JDK 클라이언트로는 순서가 흔들렸다). 명단은 `CopyOnWriteArraySet`. STOMP는 검사용 설정이 inbound·outbound 채널을 스레드 하나로 두고 클라이언트마다 DISCONNECT receipt를 기다린다.

## 옛 앱 호환(게이트)

- 세 수업 모두 lesson schema 2(≤ 4).
- `tools/library_sets/support.py`의 지원 릴리스는 build.203부터(`supported-apps.json`). 공개 릴리스 v0.1.0-build.203과 v0.1.0-build.206 둘 다 `spring-websocket` 묶음(spring-messaging 7.1.0, tomcat-embed-websocket 11.0.27 포함, 같은 jar 목록)을 고정하고 있다. 게시 도구 드라이런의 `require_publishable` 결과: websocket·stomp 두 수업이 「v0.1.0-build.203, v0.1.0-build.206」에서 열림, sse는 묶음이 없어 모든 릴리스. 그래서 옛 앱(build.203)의 과정 갱신을 막지 않는다. 코디네이터 메모의 「203에는 spring-websocket이 없을 수 있다」는 전제는 실제와 달랐다.

## 실제 채점기 검증 (`validate_redesigned_lesson`, Windows 11 · Temurin 25.0.3)

| 키 | lesson sha256 | 스텝 | 거절 오답 | 통과 대안 정답 | 시간 |
| --- | --- | --- | --- | --- | --- |
| sse-reconnect | `9be506f264a2…` | 6 | 13 | 9 | 124.8s |
| websocket-basics | `054d676d59c9…` | 5 | 11 | 6 | 225.2s |
| stomp-destinations | `b3698a11b0f0…` | 5 | 12 | 5 | 225.0s |

결과 파일: `evidence/<key>.validate.json`·`.validate.log`. 모든 스텝에서 시작 코드는 실패하고 정답은 통과한다. 테스트 입력은 스텝마다 3개.

실제 실행에서 거절되는 오개념 오답(일부):

- SSE: Content-Type을 JSON·text/html로, 빈 줄을 마지막에 한 번만(알림이 한 개로 붙음), 204에도 멈추지 않거나 한 번만 재연결, `Last-Event-ID`로 0이나 다른 헤더 이름, 처음부터 재전송·연결마다 1부터 번호, (도전) 중복만 버리기·빠진 개수를 차이 그대로·작은 번호도 새 알림으로.
- WebSocket: `message`를 글자로 붙이기, 처음 연결한 세션을 기억해 보내기, 지역 변수로 세기·처음 값 1, 반복문에서 보낸 사람에게 보내기·글 보낼 때 명단에 넣기, 닫힌 세션 건너뛰기·예외 무시(명단에 남음), (도전) 들어온 사람에게만 입장 알림·닫힌 연결 건너뛰기·명단에서 빼기 전에 퇴장 방송.
- STOMP: `enableSimpleBroker("/topic/news")`(다른 목적지 못 받음), `@MessageMapping("/app/chat")`, `@SendTo("/topic/room/*")`, 명령을 보지 않고 목적지만으로 막기(구독까지 막힘), `return null`로 조용히 버리기, `/topic/chat`만 막기, SEND 프레임의 passcode로 역할 찾기, 공지 구독을 막기.

## 반복 실행 (출력이 바뀌지 않음)

로컬 하네스(채점기와 같은 javac --release 25·같은 jar 목록·`-Dserver.port=0`)로 세 수업의 모든 답안(시작 코드·정답·대안·오답 88개)을 입력 3개씩 10번 실행했다. 88개 모두 10번 다 기대 판정(STABLE 88, FLAKY 0). `evidence/repeat-10.txt`.

## 해설 재생 (`tools/principles_lessons/record.py`)

`replay_lesson_outputs`로 재생했다: sse 6스텝·22답안, websocket 5스텝·17답안, stomp 5스텝·17답안, 보고된 문제 없음. 기록 `tools/principles_lessons/recorded/<key>.json`, 재생 근거 `evidence/<key>.replay.json`. 해설의 결과 문장을 녹화 출력과 한 줄씩 대조했다. 예: SSE 4 「1번 주문 다음에 바로 3번 배송이에요」, WebSocket 4 「A는 [2명] 안녕을 받은 뒤 서버가 닫음 1011」, STOMP 3 「A가 2번 방: 반가워까지 받았어요. 목적지는 /topic/room/1」, STOMP 5 「M도 U도 ERROR를 받았어요」.

## 로컬 검사

- `cargo test --test lesson_registry --test bundled_courses --test backend_journeys`, `cargo test --lib course_authoring_tests`: 통과(과정 83수업, 등록 137수업, 1274스텝). `evidence/cargo-tests.log`.
- `build-redesigned-git.py --check`, `build-redesigned-course-bundle.py --check`, `build-kpc-course.py`, `narrate.py --check`: 통과.
- `test_lesson_registry`(137), `test_narration_openings`(1274): 통과. `tools/` 전체 pytest의 실패 9건(`KeyError: 'aice'`, 분류 테스트)은 HEAD 임시 worktree에서도 같은 9건이다.
- 해설 의미 검토(`make.py --review --only …`, 작성자 문맥 검토, 사람 검토 아님): 모든 「조심하세요」 문장에 메모.
- 발음 검토(`docs/speech-pronunciation-review.json`): 이 세 수업에서만 나온 새 항목 41개(STOMP 명령 약자, 클래스·메서드, `/topic/...` 같은 목적지 경로, `text/event-stream`)에 as-written 결정을 남겼다. `pronunciation-review.test.mjs`의 실패 3건은 HEAD에서도 같고, 새 수업 때문에 늘어난 항목은 없다.
- make.py를 `--only` 없이 돌리면 이 Windows 작업본에서 옛 수업 파일(approved-prd의 문서 해시 등)이 바뀌어서, 그 변경은 되돌리고 새 세 수업만 `--only`로 다시 만들었다.

## CI

- Principles runtime 47724620257(Linux, `LATER_ORDER`, 커밋 4cfef999): `PASS sse-reconnect`, `PASS websocket-basics`, `PASS stomp-destinations`, 작업 성공. 다음 커밋 7b2d9d32는 change_history `reason` 한 줄만 바꿔 수업 파일이 같다.
- Library sets runtime 47727082629(7b2d9d32): 성공. `spring-websocket` 묶음 프로브(정답 통과, 미등록 거절, 주입 핸들러 대안 통과).
- Player pilot 47727086003(7b2d9d32, core, `lesson_cases='[sw][set][eob][-ms]??[cdk]*'` = 새 사례 3개만): windows-latest와 macos-15-intel의 「Check authored file-backed lesson cases」에서 세 수업 모두 PASS. 실패 단계는 #33 실행 47713692961과 같은 기존 실패다(windows·intel 「Drive the native WebView…」, macos-15 arm64 「Check hierarchy…」의 `engineer-c-arrays reject: No guard`). main의 Player pilot도 실패 상태다.
- 첫 Player pilot 47724626448(4cfef999)은 change_history 항목에 `reason`이 없어 매니페스트 파싱이 실패했다(`missing field reason`). 7b2d9d32에서 고쳤고 로컬 cargo 테스트도 그 뒤 통과했다.

## 게시 (2026-12-07)

- 게시 직전 드라이런: 공개 course.json blob `758ac376`(84수업, 앞선 드라이런 때 `fcb2f003` 81수업에서 다른 워커가 3개를 더 게시) → 87수업. 차이는 수업 참조 3개 추가(sse 49번째 `http-reuse-cache` 뒤, websocket 58번째 `spring-rest-validation` 뒤, stomp 59번째), 예고 3개, 변경 이력 1줄, scope_note에 「, SSE 재연결과 WebSocket·STOMP 실시간 통신」 추가뿐. 기존 84수업 참조는 바이트와 순서가 같고, `cors-origins`는 여전히 없다. 기존 태그는 건드리지 않았다.
- `python tools/publish-realtime-lessons.py --publish`: `publish_file`(require_publishable 게이트, schema 2 ≤ 4)로 수업 저장소와 불변 태그를 만들고 내용을 대조했다. 과정 쓰기는 `gated_put`.
  - `jhs512/mq3-lesson-redesigned-sse-reconnect@sse-reconnect-1` (태그 커밋 `425cf01f4d8c`, lesson sha256 `9be506f264a2…`)
  - `jhs512/mq3-lesson-redesigned-websocket-basics@websocket-basics-1` (태그 커밋 `746f8a11619c`, lesson sha256 `054d676d59c9…`)
  - `jhs512/mq3-lesson-redesigned-stomp-destinations@stomp-destinations-1` (태그 커밋 `6e0c3d482bc5`, lesson sha256 `b3698a11b0f0…`)
- 과정 커밋 `d37676c20604faf4eb11a13e76bea0b3ea768712`, 공개 87수업, blob `f3ed1ecb32b8`, course.json sha256 `a25de3c231e58b891ad80ce2457d102f3236cfed20a7ff16b9d027d0cccdf99f`. `--verify-only`로 다시 받아 참조·위치·예고·scope_note를 대조했다. `evidence/publish.log`.
- 공개 앱 v0.1.0-build.206: 설치된 실행 파일 해시 `38baf4ac…`(#33 근거의 build.206과 같음). 수업 링크(`molipquest://open?course=jhs512/mq3-course-redesigned-java-backend&lesson=<id>`)로 세 수업을 열었다. 예고와 문제 목록이 보였다(SSE 0/6, WebSocket 0/5, STOMP 0/5). 이 기기에서는 백그라운드 클릭 도구가 막혀(agent-desktop 헤드리스, Orca computer-use 스크립트가 백신에 차단) 화면을 빼앗지 않는 범위에서 열기·화면 확인까지만 했다. 코드 실행·제출은 하지 않아 진도는 남기지 않았다. 화면: `evidence/build206-*.png`. 앱 안의 실제 실행은 위 실제 채점기·CI(Windows·macOS) 결과로 대신한다.

## 알려진 한계

- 웹소켓·STOMP 클라이언트는 학습용 준비 파일의 작은 raw-socket 클라이언트다. 브라우저의 WebSocket·STOMP.js, SockJS, 하트비트는 다루지 않는다.
- STOMP 권한 단계의 passcode 열쇠는 「연결 때 한 번 확인한 역할을 세션에 둔다」를 보이는 모형이고 실제 인증이 아니다(본문과 출처에 적음). 실제 메시지 보안은 Spring Security(#27).
- 스프링 앱을 띄우는 스텝은 실행 한 번에 3~5초가 걸린다(채점 한 번 ~10~15초).
