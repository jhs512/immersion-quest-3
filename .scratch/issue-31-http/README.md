# 이슈 #31 수업 A HTTP 연결 재사용과 캐시 검증 — 검증 근거

상위: #10 분할 계획(PR #20의 `.scratch/issue-10-backlog-split/`). 2026-12-06 오너 위임 결정으로 사람 검토 없이 진행했다. 이 문서는 수업 A만 다룬다. 수업 B(CORS)는 아래 「수업 B」 절을 본다.

## 수업

| 키 | 제목 | 스텝 | 런타임 |
| --- | --- | --- | --- |
| `http-reuse-cache` | 연결 재사용과 캐시 검증 · 다시 받지 않아도 되는 응답 | 7 (마지막은 도전) | `java` (JDK 25 단일 파일) |

- 원본 모듈: `tools/principles_lessons/x1_http_reuse_cache.py`. `make.py`의 `MODULES`와 `LATER_ORDER`에 넣어 principles-runtime CI가 같은 실제 엔진으로 검사한다.
- JDK 표준 API만 쓴다: `com.sun.net.httpserver.HttpServer`(루프백 빈 포트), `java.net.http.HttpClient`(HTTP/1.1). 새 런타임·라이브러리 묶음·앱 릴리스는 필요 없다.
- 서버와 클라이언트가 한 프로그램 안에 있다. 서버가 본 클라이언트 쪽 포트로 연결 수를 센다. 시간은 실제 시계 대신 입력의 「초」라서 출력이 늘 같다.
- 요청 중 예외가 나도 `try-finally`로 서버를 멈춘다. 그래서 오답이 20초 시간 제한이 아니라 실제 예외로 끝난다(예: `Connection` 제한 헤더 → `IllegalArgumentException`, 1초).
- 선수: `network-http` → `http-reuse-cache`. 카탈로그와 공개 과정에서 `network-http` 바로 뒤에 둔다. 기존 수업의 상대 순서는 바뀌지 않는다.

| 스텝 | 새 개념 | 고칠 줄 | 이슈 범위 |
| --- | --- | --- | --- |
| 1 `one-client-reuses` | 한 HttpClient가 연결을 다시 씀(keep-alive) | 2 | 요청 여러 번의 TCP 연결 수 |
| 2 `connection-close` | 응답 헤더 `Connection: close` | 1 | `Connection: close`와 비교 |
| 3 `client-uses-cache-on-304` | 304에는 본문이 없고 클라이언트가 가진 본문을 씀 | 1 | ETag/If-None-Match로 304 |
| 4 `server-sends-304` | 서버의 If-None-Match 비교 | 1 | 〃 |
| 5 `etag-follows-content` | 표현과 함께 바뀌는 ETag(길이 태그의 반례) | 1 | 〃 |
| 6 `max-age-skips-request` | `Cache-Control: max-age`와 새것 판단(나이 < max-age) | 1 | `Cache-Control`의 의미 |
| 7 `cache-directives-challenge` | `no-cache`(저장+확인)와 `no-store`(저장 안 함), 연결 재사용과 조합 | 3 | 도전 |

## 실제 채점기 검증 (`cargo run --example validate_redesigned_lesson`)

| 키 | lesson sha256 | 스텝 | 거절 오답 | 통과 대안 정답 | 시간 |
| --- | --- | --- | --- | --- | --- |
| http-reuse-cache | `5cfeeb5eb71c…` | 7 | 14 | 7 | 137s |

결과 파일: `evidence/http-reuse-cache.validate.json`. 시작 코드는 모든 스텝에서 실패하고, 정답은 통과한다. 테스트 입력은 스텝마다 3~4개(변형 입력)다.

실제 실행에서 거절되는 오개념 오답:

- keep-alive를 헤더로 켜기(1): 요청마다 새 클라이언트를 두고 `Connection: keep-alive`를 붙임 → JDK가 제한 헤더로 막아 예외.
- 모든 응답에 `Connection: close`(2): 평소에도 연결 수가 요청 수와 같아짐.
- `Keep-Alive: timeout=0`으로 닫기(2): 연결이 계속 재사용됨.
- 304를 실패로 보고 태그 없이 다시 GET(3): 서버가 보낸 합계가 늘어남.
- 문자열 `==`로 태그 비교(4), If-None-Match가 있기만 하면 304(4): 304가 안 나오거나 수정 뒤 낡은 문서.
- 요청마다 새 태그(`System.nanoTime`)(5), 글자 수 태그(5): 304가 사라지거나 길이가 같은 수정을 놓침.
- 가진 본문 확인 없이 나이만 비교(6), `<=`로 경계 포함(6).
- `no-cache`를 저장 금지로 읽기(7), `no-store`도 저장(7), 요청마다 새 클라이언트(7).

## 해설 재생 (`tools/principles_lessons/record.py`)

`cargo run --example replay_lesson_outputs`로 재생했다: 7 스텝, 21 답안, 보고된 문제 없음. 기록은 `tools/principles_lessons/recorded/http-reuse-cache.json`, 재생 보고는 `evidence/http-reuse-cache.replay.json`. 해설의 결과 문장(「연결 #1, #2, #3」「두 번째는 304, 0바이트인데 문서 칸이 비었어요」「요청은 2번」 등)을 녹화된 실제 출력과 한 줄씩 대조했다.

## 로컬 검사

- `cargo test --test lesson_registry --test bundled_courses --test backend_journeys`, `cargo test --lib course_authoring_tests`: 통과(과정 65수업, 등록 119수업, 1171스텝).
- `build-redesigned-git.py --check`, `build-redesigned-course-bundle.py --check`, `build-kpc-course.py`, `narrate.py --check`: 통과.
- `test_narration_openings`, `test_lesson_registry`, `test_lesson_prd`, `test_redesigned_highlights`, `test_narration_review`, `test_library_set_support`: 통과. `test_narration_openings`의 스텝 합계는 main에서 이미 1145로 낡아 있었다(#38 뒤 1164). 이번에 1171로 맞췄다.
- 발음 검토(`docs/speech-pronunciation-review.json`): 이 수업에서 새로 나온 6개 항목만 결정을 남겼다. `assets/speech/pronunciation-review.test.mjs`의 실패 3개는 main에도 있는 다른 수업의 미검토 항목이다. 이 수업의 항목은 그 목록에 없다.

## 알려진 한계

- `HTTP/1.1`은 공용 발음 규칙에서 「HTTP/1 점 일」로 읽힌다. 공개된 `network-http`(21곳)와 같은 기존 동작이다. 공용 사전 변경은 범위 밖이라 `member:.version` 항목을 unresolved로 남겼다.
- 클라이언트 캐시는 max-age·no-cache·no-store만 따르는 작은 모형이다. 브라우저 캐시 전체(public/private, Vary, 휴리스틱 신선도)는 다루지 않고 PRD의 범위 밖에 적었다.
- 「같은 클라이언트 → 연결 1개」는 JDK 25 HttpClient의 연결 풀 동작이다. 순차 요청에서 Windows JDK 25로 스텝 1·2·7 정답을 각각 20번 실행해 20번 모두 같은 출력이었다. macOS는 아래 CI로 확인한다.

## 수업 B (CORS)

기존 런타임으로 실제 브라우저의 CORS 거절을 관찰할 수 없다. `web` 런타임(`assets/web-runner.cjs`)은 `file://` 페이지만 열고 HTTP 서버를 띄우지 않으며, 다른 런타임에는 브라우저가 없다. 코디네이터 결정(2026-12-07): 수업 B는 별도 브랜치·PR로 두 루프백 출처를 띄우는 `web` 실행 방식의 앱 지원 코드·테스트와 로컬 초안·검증까지만 하고, 게시·릴리스하지 않는다. 이슈 #31은 B가 게시될 때까지 열어 둔다.
