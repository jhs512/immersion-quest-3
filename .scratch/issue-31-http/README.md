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

## CI (실제 엔진·Windows·macOS)

- Principles runtime validation 실행 47666217350(ubuntu-24.04, JDK 25 실제 엔진): `PASS http-reuse-cache`, 작업 성공.
- Player pilot validation 실행 47666214539(core, `lesson_cases=http-*`): 「Check authored file-backed lesson cases」 단계에서 windows-latest와 macos-15-intel 모두 `PASS http-reuse-cache`.
- 같은 실행의 실패 세 건은 이 수업과 무관한 기존 실패다. windows-latest·macos-15-intel의 「Drive the native WebView through the production player」(앱 프로세스 종료 코드 1), macos-15(arm64)의 `engineer-c-arrays reject: No guard`. 이미 게시된 #21 직전 실행 47633978860에서 세 작업이 같은 단계로 실패했다. macos-15(arm64)는 이 실패 때문에 수업 사례 단계까지 가지 못했다.

## 게시 (2026-12-07)

- 게시 직전 드라이런: 공개 course.json blob `1c98b0fd9bfb`(66수업) → 67수업. 차이는 수업 참조 1개 추가(network-http 바로 뒤 47번째), 그 수업의 예고 1개, 변경 이력 1줄, scope_note에 「, HTTP 연결 재사용과 캐시 검증」 추가뿐이다. 기존 66수업의 참조는 바이트까지 같고 순서도 같다. 기존 태그는 건드리지 않는다.
- `python tools/publish-http-reuse-cache-lesson.py --publish`: 수업 저장소 `jhs512/mq3-lesson-redesigned-http-reuse-cache`와 불변 태그 `http-reuse-cache-1`을 만들고 검증했다(sha256 `5cfeeb5e…`). 첫 실행은 course.json을 다시 읽는 중에 네트워크 시간 초과로 멈췄다(course.json은 쓰기 전이었다). 같은 명령을 다시 실행했다. 수업 파일은 같은 내용이라 건너뛰었고, course.json은 최신본(blob 그대로 `1c98b0fd9bfb`) 위에 병합했다.
- 과정 커밋 `81431c6f5d9e`, 공개 67수업, course.json sha256 `4ad18866a4506f559b2c8bcf79b44e802692f83f28f3d2b38c2db4e77414e304`. `--verify-only`로 다시 받아 수업 참조·위치·예고·scope_note를 대조했다.
- 공개 앱 v0.1.0-build.203: Windows 설치 파일 sha256 `e1ca6ba2…0585`가 SHA256SUMS와 일치한다. 설치한 뒤 수업 링크(`molipquest://open?course=…java-backend&lesson=lsn_db1c960e…`)로 열었다. 예고와 문제 7개(0/7)가 보였다. 문제 1을 시작하고 시작 코드를 입력 3으로 「코드 실행」하자 녹화된 출력이 그대로 나왔다(`요청 1: 200 연결 #1` … `연결 수 3`, 1.11초).

## 알려진 한계

- `HTTP/1.1`은 공용 발음 규칙에서 「HTTP/1 점 일」로 읽힌다. 공개된 `network-http`(21곳)와 같은 기존 동작이다. 공용 사전 변경은 범위 밖이라 `member:.version` 항목을 unresolved로 남겼다.
- 클라이언트 캐시는 max-age·no-cache·no-store만 따르는 작은 모형이다. 브라우저 캐시 전체(public/private, Vary, 휴리스틱 신선도)는 다루지 않고 PRD의 범위 밖에 적었다.
- 「같은 클라이언트 → 연결 1개」는 JDK 25 HttpClient의 연결 풀 동작이다. 순차 요청에서 Windows JDK 25로 스텝 1·2·7 정답을 각각 20번 실행해 20번 모두 같은 출력이었다. macOS는 아래 CI로 확인한다.

## 수업 B (CORS)

기존 런타임으로 실제 브라우저의 CORS 거절을 관찰할 수 없다. `web` 런타임(`assets/web-runner.cjs`)은 `file://` 페이지만 열고 HTTP 서버를 띄우지 않으며, 다른 런타임에는 브라우저가 없다. 코디네이터 결정(2026-12-07): 수업 B는 별도 브랜치·PR로 두 루프백 출처를 띄우는 `web` 실행 방식의 앱 지원 코드·테스트와 로컬 초안·검증까지만 하고, 게시·릴리스하지 않는다. 이슈 #31은 B가 게시될 때까지 열어 둔다. B 브랜치는 `jhs512/lesson-31-cors-runtime`이고, 근거는 그 브랜치의 이 파일 「수업 B」 절에 있다.

### 수업 B 초안과 검증 (브랜치 `jhs512/lesson-31-cors-runtime`, 게시하지 않음)

| 키 | 제목 | 스텝 | 실행 |
| --- | --- | --- | --- |
| `cors-origins` | CORS · 서버는 응답했는데 브라우저가 막아요 | 5 (마지막은 도전) | `web` 두 출처 방식(과제 `web_api`, 수업 형식 5) |

앱 지원:

- `assets/web-runner.cjs`는 과제에 `web_api`가 있으면 페이지와 학습자의 `server.cjs`를 루프백 빈 포트 두 개(페이지 출처, API 출처)로 띄운다. 그래서 실제 Chromium이 CORS를 적용한다.
- 서버가 받은 요청은 `[API 출처 서버] PUT /api/notes · Origin: 페이지 출처 → 204`처럼 메서드·경로·Origin·답한 상태로 기록된다.
- 출력 순서는 늘 같다. 서버 줄이 먼저 나오고, 그 뒤에 브라우저 콘솔 줄이 나온다. 동작 뒤에는 열린 요청이 없고 300 ms 동안 새 기록이 없을 때까지 기다린다. 포트 번호는 (페이지 출처)·(API 출처)로 바꿔 보여 준다.
- 검사 종류 `log`(서버 기록 정규식)와 `direct`(브라우저 밖 Node fetch, 헤더 값의 `{{PAGE_ORIGIN}}`은 페이지 출처)가 있다.
- 일반 실행도 입력·클릭·브라우저 밖 요청을 재생한다. 단언은 하지 않는다.
- 이런 스텝에는 실시간 미리보기가 없다. 그래서 플레이어는 실행 결과 글을 보여 준다.
- `repository_course.rs`: `web_api`는 web 과제의 `.cjs` 파일(진입 파일 또는 `files`)이어야 하고, 수업 형식 5와 짝이다.
- `require_publishable`은 최신 공개 릴리스가 형식 5를 받아들일 때만 게시한다. 2026-12-07 실제 호출 결과는 `v0.1.0-build.203 does not accept lesson schema 5`다.

검증:

- 실제 채점기 `validate_redesigned_lesson`:
  - 5스텝 통과, 기록된 오답 10개 거절, 대안 정답 5개 통과, 163초.
  - lesson sha256 `e2ad9252dc47…`.
  - 결과 파일 `evidence/cors-origins.validate.json`.
  - 시작 코드는 모든 스텝에서 실패한다.
- 거절되는 오개념 오답:
  - 서버 자신의 출처(`API_ORIGIN`)를 허락
  - 응답에 `Origin` 헤더
  - `Allow-Headers` 없이 `Allow-Methods`만
  - 허락 헤더를 PUT 응답에 붙임
  - 직접 만든 헤더(`X-Requested-With`)로 바꿔 미리 묻기 유발
  - Origin 비교로 관리 주소 보호(꾸민 Origin이 200)
  - 키가 있기만 하면 통과
  - 출처 허락을 GET 응답에만
- 해설 재생(`record.py`): 15개 답안을 실행했고 보고된 문제는 없었다. 해설의 결과 문장을 녹화된 실제 출력과 한 줄씩 대조했다. 예: 시작 코드에서 서버는 `→ 200`인데 콘솔은 `blocked by CORS policy: No 'Access-Control-Allow-Origin' header`, 화면은 「불러오지 못했어요」.
- `cargo test`: 아래가 통과했다(과정 66수업, 등록 120수업, 1176스텝).
  - `web_api_origin_tests`, `web_api_lesson_schema`
  - `managed_web_tests`, `quoted_web_output_tests`
  - `lesson_registry`, `bundled_courses`, `backend_journeys`, `course_authoring_tests`
- `build-redesigned-git.py --check`, 과정 묶음 `--check`, `narrate.py --check`, `build-kpc-course.py`, Python 테스트 6종이 통과했다.
- 발음 검토: 이 수업의 새 항목 12개에 결정을 남겼다. `pronunciation-review.test.mjs`의 나머지 실패는 main에 있던 항목이다.
- CI: player-pilot `web` 그룹에서 `web_api_origin_tests`를 돌린다. principles-runtime CI에는 브라우저가 없어 `LATER_ORDER`에 넣지 않았다. 수업 사례는 player-pilot `core`의 lesson-cases 단계에서 java-react처럼 관리 브라우저로 돈다.
- CI 실행 47669993873(web·core 그룹, `lesson_cases=cors-*`):
  - 「Check authored file-backed lesson cases」 단계가 windows-latest와 macos-15-intel에서 `PASS cors-origins`.
  - `web_api_origin_tests` 두 테스트가 windows-latest, macos-15, macos-15-intel에서 ok.
  - 실패 단계: core는 A와 같은 기존 실패다. web의 「Preserve the live React webpage while the tutor demonstrates」는 `java_react_restore_student_state`가 `Timed out: 이름 저장 후 시작`(화면 「Your app is being rebuilt」)으로 실패했다.
  - 이 마지막 실패는 B 변경이 없는 A 브랜치(0e41a1c9)에서도 Windows 로컬로 똑같이 재현된다. 그래서 B 때문이 아니다.
- 코디네이터 결정대로 게시·릴리스하지 않았다. 다음 앱 변경 PR들과 묶어 머지·릴리스한 뒤 형식 5를 받는 공개 앱에서 게시한다.

### 수업 B 게시 (2026-12-07)

- 앱 지원은 PR #46으로 main에 머지됐고 v0.1.0-build.206(Source commit 4c7a854a, #44·#45·#46 포함)으로 공개됐다. 이 릴리스에서 `require_publishable`이 형식 5를 받아들인다.
- `tools/publish-cors-origins-lesson.py`: http-reuse-cache 게시 도구와 같은 범위 병합이다. 위치는 `http-reuse-cache` 바로 뒤이고, scope_note는 「HTTP 연결 재사용과 캐시 검증」 바로 뒤에 「, 다른 출처 요청을 허락하는 CORS」를 넣는다. 목록 끝에 구절을 붙이는 #24 게시 도구의 기준(「…를 제공해요. Spring Boot·JPA…」)은 그대로라 서로 막지 않는다.
- 게시 직전 드라이런: 공개 course.json blob `ae24203ab629`(68수업, 마지막 커밋 Spring DI `4f685c19`) → 69수업. 차이는 수업 참조 1개 추가(49번째, http-reuse-cache 바로 뒤), 그 수업의 예고 1개, 변경 이력 1줄(「CORS 수업을 추가했어요.」), scope_note 구절 1개뿐이다. 기존 68수업의 참조는 바이트까지 같고 순서도 같다. 기존 태그는 건드리지 않는다.
- `--publish`: 수업 저장소 `jhs512/mq3-lesson-redesigned-cors-origins`와 불변 태그 `cors-origins-1`(커밋 `8d59580a`)을 만들고 검증했다. 과정 커밋 `7ed3ff31462d`, 공개 69수업.
- 재확인: 과정 커밋의 raw course.json과 contents API 본문 모두 sha256 `8848bb16f851c62e02595446ff8d47b4dd09f125784669420ec1e000e4597258`. 태그의 raw lesson.json sha256 `01e595706f31…`이 카탈로그 참조와 같다.
- 공개 앱 v0.1.0-build.206: Windows 설치 파일 sha256 `d312a5ee…58fa7`이 SHA256SUMS와 일치한다. 조용히 설치한 뒤 `molipquest://open?course=jhs512/mq3-course-redesigned-java-backend&lesson=lsn_7741efe8-…`로 열었다. 예고와 문제 5개(0/5)가 보였다.
  - 문제 1 시작 코드 「코드 실행」(3.50초): `[API 출처 서버] GET /api/notes · Origin: 페이지 출처 → 200`, 콘솔 `blocked by CORS policy: No 'Access-Control-Allow-Origin' header`, `[화면] 메모 저장 불러오지 못했어요: Failed to fetch`. 두 출처 실행이 실제 브라우저로 돈다.
  - 시작 코드 제출은 거절됐다(실수로 Enter가 제출 버튼에 들어갔다. 진도 변화 없음).
  - `Access-Control-Allow-Origin`을 `process.env.PAGE_ORIGIN`으로 붙인 답안 「코드 실행」(2.88초): `[화면] 메모 첫 메모 장보기 저장 불러왔어요`. 제출은 브라우저 검사 3개를 통과했고 진도가 1/5가 됐다(jhs512 계정, 더하기만).
- 이슈 #31은 닫지 않았다.
