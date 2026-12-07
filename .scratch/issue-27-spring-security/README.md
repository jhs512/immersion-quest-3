# #27 Spring Security 수업 세 개

상위: #10 분할 계획. 2026-12-07 오너 위임 결정으로 사람 검토 없이 진행했다. 옛 초안 22개는 원본이 없어 새로 작성했다. 최신 `origin/main`(803fcb1f)에서 만들었고, 중간에 main(#25·#33)을 병합해 공유 파일을 `make.py --only`와 번들 빌더로 다시 만들었다.

## 수업

자바 백엔드 과정의 `spring-rest-validation` 바로 뒤에 세 수업을 둔다. 모두 `java_libraries`의 컴파일 실행이고, 묶음은 `spring-boot-web` + `spring-boot-security`(Spring Boot 4.2.0 / Spring Security 7.2.0)다. lesson.json은 schema 2라 build.203도 받는다.

| 수업 | 스텝 | 학습 목표 |
|---|---|---|
| A `spring-security-authn` 「인증 · 누구인지 모르면 401」 | 5 | 필터 규칙, Basic 로그인으로 401·200 나누기, Principal, 위임 비밀번호 인코더, 도전 |
| B `spring-security-authz` 「인가 · 누구인지 알아도 남의 글은 403」 | 5 | hasRole, 규칙 순서(첫 일치), 소유자 검사 403, 익명 수정은 필터에서 401, 도전 |
| C `spring-security-browser` 「세션·CSRF·CORS · 브라우저가 대신 보내는 것들」 | 6 | 로그인 폼과 세션 쿠키, CSRF 토큰, 상태를 바꾸는 GET 금지, CORS 출처·쿠키 허용, 사전 요청, 도전 |

합계 16스텝. 학생은 스텝마다 준비 코드의 1~3줄만 바꾼다.

## 채점 방식

Main.java 아래 검사 코드(학생은 고치지 않음)가 `server.port=0`으로 띄운 앱에 실제 HTTP 요청을 보낸다. 판정 근거는 stdout의 **상태 코드(401/403/200/302/405)**, **응답 본문**, **다시 읽은 데이터**다. 스프링 부트 로그는 stderr라 채점에 들어가지 않는다.

- A·B: `[이름:비밀번호] METHOD 경로 [본문]` 입력을 Basic 인증 요청으로 보낸다. 401에는 `[로그인 요청: Basic]`(WWW-Authenticate)을 붙인다. 컨트롤러가 요청을 받으면 한 줄을 먼저 찍어, 필터에서 막혔는지 컨트롤러까지 왔는지 출력으로 구별한다. 수정·삭제 뒤에는 다시 읽어 데이터가 정말 바뀌었는지 본다.
- 저장된 비밀번호는 `{bcrypt}$2a$10$(솔트와 해시 53자)`처럼 가려 찍는다. 해시는 실행마다 달라서다.
- 기본 오류 JSON의 timestamp는 `…`로 가린다.
- C: `CookieManager`로 브라우저 하나를 흉내 낸다. 로그인은 GET /login의 숨은 `_csrf`를 읽어 폼으로 보낸다. 「내 화면」 요청은 /csrf에서 받은 토큰을 헤더로 싣는다. 「다른 사이트」 요청은 같은 쿠키를 싣지만 토큰이 없고 Origin이 `http://evil.example`이다. 「출처」 요청은 쿠키 없는 사전 요청(OPTIONS)을 먼저 보내고, 허락받았을 때만 본 요청을 보낸다. 화면이 응답을 읽는지는 Fetch 규칙(ACAO가 그 출처이고 ACAC가 true)으로 판정한다.

## 실험으로 확인한 스프링 동작 (수업 내용의 근거)

- 로그인 방법(httpBasic/formLogin)이 없으면 익명 요청도 403(본문 없음)이다. httpBasic을 켜야 401과 `WWW-Authenticate: Basic`이 나온다(A1→A2).
- `{id}` 접두어가 없는 저장값(BCrypt 원문 해시)은 맞는 비밀번호도 401이다(A4 오답, A5).
- 규칙은 첫 일치다. `/admin/**` hasRole 뒤에 둔 `/admin/health` 규칙은 쓰이지 않는다(B2). `anyRequest()` 뒤에 규칙을 붙이면 앱이 시작하지 못한다(A1·B1 오답).
- `hasAuthority("ADMIN")`은 `roles("ADMIN")`(ROLE_ADMIN)과 맞지 않는다(B1 오답, B5).
- `/error` 디스패치도 보안 필터를 거친다. 그래서 익명이 컨트롤러에서 예외를 내면 401로 덮인다. B4는 이 함정을 피하려고 「컨트롤러 줄」로 필터 거절과 컨트롤러 거절을 구별한다.
- `origins="*"`와 `allowCredentials="true"`를 함께 쓰면 앱이 시작하지 못한다(C4 오답).
- `@CrossOrigin`만으로는 쿠키 없는 사전 요청이 302 /login이다. `http.cors(Customizer.withDefaults())`를 더해야 200이 된다(C5). CORS를 켠 뒤 다른 출처는 `403 Invalid CORS request`다(C4).

## 실제 채점기 검증 (`cargo run --example validate_redesigned_lesson`, Windows 11 · Temurin 25.0.3)

앱과 같은 채점기로 실제 컴파일·실행했다(`evidence/*.validate.json`, `*.validate.log`). 스텝마다 준비 코드는 실패하고 정답은 통과한다. 흔한 오답은 거절되고, 다른 정답은 통과한다.

| 수업 | 결과 | 다른 정답 | 거절한 오답 | lesson.json sha256 |
|---|---|---|---|---|
| A | 5스텝 통과, 254.5초 | 5 | 7 | `6f31c817…` |
| B | 5스텝 통과, 287.8초 | 5 | 9 | `47e55f13…` |
| C | 6스텝 통과, 306.7초 | 6 | 8 | `a1b015f6…` |

거절하는 오답(오개념):

- A: `anyRequest().authenticated()`만 두어 /hello까지 막기, anyRequest 뒤에 규칙 붙이기, httpBasic 대신 formLogin(익명 302), 이름을 코드에 적기, 방식 이름 없는 BCrypt 해시, 도전에서 로그인 방법만·저장 방식만 고치기.
- B: hasAuthority("ADMIN"), anyRequest 뒤 규칙, 아래에 둔 permitAll, 바꾼 다음에 검사, 글자로만 알리고 200, 규칙은 두고 null 비교만 지우기, 컨트롤러에서 익명에게 403, 도전에서 주인 검사 빼기·`ADMIN`으로 찾기.
- C: 없는 로그인 화면(/signin), /memos만 CSRF에서 빼기, 메서드 없는 RequestMapping, 별표+쿠키 허용(시작 실패), 쿠키 허용 빼기, 모든 요청 permitAll, 도전에서 cors만·GET만 고치기.

## 해설

해설은 손으로 쓴 say/run/patch/submit이다. `replay_lesson_outputs`로 재생했다(`evidence/*.replay.json`): A 5스텝·12답안, B 5스텝·14답안, C 6스텝·14답안, 문제 없음. 기록은 `tools/principles_lessons/recorded/*.json`이다. 해설의 결과 문장(「403 (본문 없음)」, 「익명은 401, 로그인 요청 안내가 Basic」, 「bob은 맞는 비밀번호로도 401」, 「alice의 /admin/health가 403」, 「익명 PUT은 401이에요. 컨트롤러 줄도 없죠」, 「admin도 403」, 「로그인 alice → 401」, 「다른 사이트의 POST는 403」, 「같은 GET이 이제 405」, 「허용 출처가 별표」, 「403 Invalid CORS request」, 「사전 요청이 302」 등)은 녹화된 실제 출력과 하나씩 대조했다. 도전 스텝의 중간 실행(반쯤 고친 상태)도 녹화 출력과 같다.

말하는 문장은 45자 이내다. 「조심하세요」는 스텝마다 하나씩 다르게 두고, 기록된 오답과 연결해 `narration-review.json`에 작성자 문맥 검토로 남겼다(사람 검토 아님).

## 회귀

- 로컬 cargo 테스트 통과(`evidence/cargo-tests.log`): `lesson_registry`(137수업·1274스텝), `backend_journeys`(83), `bundled_courses`(java-backend 83), `content_updates`, `code_flow_policy`, `course_authoring_tests`, `library_sets`.
- `tools/test_*.py`는 5개만 실패한다: `test_lesson_classification`, `test_pandas_head_checker`, `test_plot_bar_checker`, `test_publish_principles_expansion`(main에서도 같게 실패), `test_sql_visible_tables`(Docker가 꺼져 있어 `docker compose down` 실패).
- `build-kpc-course.py` 통과(`evidence/build-kpc-course.log`).
- GitHub Actions:
  - Library sets runtime 47725199384 성공.
  - Player pilot 47725203008(core, `spring-security-*`):
    - Windows에서 `PASS spring-security-authn`·`PASS spring-security-authz`·`PASS spring-security-browser`.
    - 그 뒤 「Drive the native WebView through the production player」 단계에서 오류 메시지 없이 실패했다. #26 기록대로 원래 있던 문제다.
    - macOS-intel은 `PASS spring-security-authn` 뒤 취소됐다. 다시 돌린 47731591665도 같은 자리에서 45분 job 제한에 걸렸다.
  - Principles runtime 47725195965는 60분 job 제한에 걸려 취소됐다.
    - 그때까지 앞선 수업은 모두 PASS였다.
    - 이 세 수업은 BEGIN만 찍히고 끝나지 못했다. 수업이 늘어 전체 검사가 60분을 넘는다.
    - CI 설정은 바꾸지 않았다. 시간 제한을 늘리거나 나눠 돌리는 것은 오너 판단으로 남긴다.

## 게시

`tools/publish-spring-security-lessons.py`:

- `require_publishable`: 최신 공개 릴리스가 `spring-boot-web`과 `spring-boot-security`를 모두 고정해야 게시한다. 수업의 묶음이 정확히 이 두 개인지도 확인한다.
- 수업 schema가 4 이하인지 확인한다.
- 최신 공개 course.json을 받아 그 위에 세 참조만 `spring-rest-validation` 뒤에 넣는다. 바뀌는 필드는 `lessons`·`lesson_previews`·`scope_note`·`change_history`뿐이어야 한다. 기존 참조·순서는 그대로여야 한다.
- 계획 실행(`evidence/publish-plan.log`): 라이브 `fcb2f003` 81수업 → 84수업, 새 참조 셋, 57번째 뒤에 배치. cors-origins는 다시 넣지 않는다.
- `--publish`(`evidence/publish.log`). 게시 도구가 실행 순간에 최신 공개본(81수업, #25 반영본)을 다시 받아 그 위에 병합했다:
  - `require_publishable` 통과: 공개 릴리스 build.203·build.206이 두 묶음을 모두 고정한다.
  - 불변 태그 `spring-security-authn-1`·`spring-security-authz-1`·`spring-security-browser-1`을 게시했다.
  - 과정 커밋 `24d3ee04`(부모 `8bc9447d`). 84수업, course.json sha256 `32f882ac…`.
- 공개본을 다시 받아 대조했다(`evidence/live-before.course.json`, `live-after.course.json`):
  - 기존 81수업의 참조·순서·미리보기가 그대로다.
  - 바뀐 필드는 `change_history`·`lesson_previews`·`lessons`·`scope_note` 네 개뿐이다.
  - 새 수업은 `spring-rest-validation` 바로 뒤 57·58·59번째다. cors-origins는 없다.
  - 변경 이력 맨 앞 줄은 「Spring Security 인증·인가·브라우저 보안 수업 세 개를 추가했어요.」다.
  - scope_note에 「Spring Security 인증·인가와 세션·CSRF·CORS」가 들어갔다.
  - 공개 태그의 lesson.json sha256이 검증한 파일과 같다(`6f31c817…`, `47e55f13…`, `a1b015f6…`). 셋 다 `schema_version` 2다.

## 공개 앱 확인

- 공개 앱 build.206(`%LOCALAPPDATA%/Programs/MolipQuest3`)을 실행했다. 텔레메트리의 이번 `app.start`는 `app.build` 206이다. 자바 백엔드 과정 Spring 분류에 다음이 보인다(접근성 트리):
  - 「수업57 · 인증 · 누구인지 모르면 401」: 선택, `spring-security-authn-1`, 선수 입력 검증과 오류 응답·비밀번호와 서명·HTTP 요청과 응답, 필수 문제 0/5.
  - 「수업58 · 인가 · 누구인지 알아도 남의 글은 403」: `spring-security-authz-1`, 선수 인증, 0/5.
  - 「수업59 · 세션·CSRF·CORS · 브라우저가 대신 보내는 것들」: `spring-security-browser-1`, 선수 인가·HTTP 요청과 응답, 0/6.
- 앱이 오너 실계정으로 로그인돼 있어 수업을 열거나 실행·제출하지 않고 닫았다. 계정 진도를 남기지 않기 위해서다. 채점 통과는 위의 실제 채점기 검증과 CI 실제 엔진으로 확인한다. 해설 음성·강조 동기는 앱에서 들어 보지 않았다.
- build.203: 세 수업은 schema 2이고, 게시 도구가 build.203도 두 묶음을 고정한다고 확인했다(「opens in the supported app releases v0.1.0-build.203, v0.1.0-build.206」). build.203 앱을 직접 실행해 보지는 않았다.
