# 이슈 #25 REST 저장과 API 테스트 — 검증 근거

상위: #10 분할 계획(PR #20의 `.scratch/issue-10-backlog-split/`). 2026-12-06 오너 위임 결정으로 사람 검토 없이 진행했다. 옛 초안은 원본이 없어 새로 작성했다. 최신 `origin/main`(4c7a854a) 위에 PR #51 브랜치(#26 JPA, 그 안에 #47 Spring Boot 웹·#48 DB 마무리)를 병합하고 그 위에서 만들었다.

## 수업

| 키 | 제목 | 스텝 | 런타임 |
| --- | --- | --- | --- |
| `rest-crud-persistence` | REST와 저장 · 다시 켜도 남는 글 | 5 (마지막은 도전) | 전부 `java_libraries` + `spring-boot-web`·`h2`(컴파일 실행) |
| `rest-api-test` | API 테스트 · 일부러 깨 보면 보이는 것 | 4 (마지막은 도전) | 같음 |

- 원본 모듈: `tools/principles_lessons/u1_rest_crud_persistence.py`, `u2_rest_api_test.py`, 공용 검사 코드 `rest_common.py`. `make.py`의 `MODULES`·`LATER_ORDER`에 더했다. 게시 도구 `tools/publish-rest-test-lessons.py`.
- 형식: 두 lesson.json 모두 `schema_version` 2(옛 앱 build.203도 받는 형식). 게시 도구가 4 이하인지, 모든 스텝이 정확히 `spring-boot-web`+`h2`인지 따로 확인한다.
- 런타임 판단: 이슈는 「#22의 `spring-boot-web` + `h2`(+ 테스트 라이브러리 필요 여부는 #22에서 결정)」이다. 고정 묶음에 spring-test(MockMvc)가 없고, 새 묶음은 앱 릴리스가 먼저 필요하다. 그래서 이슈 문구의 「MockMvc(또는 실제 요청)」 중 실제 요청을 골랐다. 웹 묶음에는 spring-jdbc가 없어 스프링 DB 자동 설정 없이 저장소 클래스가 `DriverManager`로 실행 폴더의 H2 파일(`jdbc:h2:./memo`)에 접속한다(선수 `java-jdbc`와 같은 API). JPA는 #26에서 다룬다.
- 채점 A: 준비 파일 `app/Check.java`가 앱을 켜고 입력 한 줄마다 실제 HTTP 요청을 보내 `상태 [Location=경로] Content-Type 본문`을 한 줄로 출력한다. `재시작` 줄에서는 컨텍스트를 닫고 같은 실행 폴더에서 다시 켠다(자바 메모리는 비고 파일은 남음). Location의 `http://127.0.0.1:포트`는 떼고 비교한다.
- 채점 B: 학습자는 Main.java의 테스트만 쓴다. 준비 파일은 테스트 대상 앱 `MemoApp.java`, 버그 저장소 `Bugs.java`(`@Primary @Profile("버그 이름")`), 테스트 실행기 `Api.java`다. 입력 한 줄(`정상` 또는 `버그 이름`)마다 새 DB 파일로 앱을 켜고 테스트를 돌려 `[앱] 이름: 통과|실패 - 기대 …, 실제 …`를 출력한다. 출력 비교라서 「정답 테스트는 정상 앱에서 통과, 버그 심은 앱에서 실패」가 채점 자체다(이슈의 테스트 단계 완료 기준).
- 흐름 A: `@Repository`를 리스트 저장소에서 JDBC 저장소로 옮겨 재시작 뒤 목록이 `[]`에서 남음으로(1) → 만들기 200을 `ResponseEntity.created`의 201과 `Location=/memos/번호`로(2) → 빈 Optional의 `get()` 500을 404로(3) → UPDATE의 `executeUpdate` 행 수 0이면 404(없는 번호의 200 `{"id":9,…}` 거짓 응답을 목록과 비교)(4) → 도전: WHERE 없는 DELETE가 목록을 비우는 것과 없는 번호의 204를 함께 고침(5).
- 흐름 B: 기대값 200을 약속의 201로, 저장-실패 앱은 「기대 201, 실제 500」(1) → 상태 코드만 보는 테스트가 제목-빠짐 앱에서도 통과, 제목 확인을 더해 「기대 "요가", 실제 ""」(2) → 「다시 켜도」 테스트에 `api.restart()`를 넣어 메모리-저장 앱에서 「기대 200, 실제 404」(3) → 도전: 지우기 테스트에 남은 글 200과 없는 글 404 확인을 더해 WHERE-빠짐·없는-글-204 두 앱을 모두 잡음(4).
- 학습자 수정은 스텝마다 1~3줄(A 도전은 SQL 2줄 + 컨트롤러 1줄). 코드 흐름 보기는 쓰지 않는다(`java_libraries`는 추적 불가, 원칙 10).
- 자리: `sql-version-retry` 바로 뒤, `jpa-entity-lifecycle` 앞에 A·B. 선수: A = `spring-rest-validation`, `java-jdbc`, `h2-memory-file` / B = `rest-crud-persistence`, `java-testing`. 분류 `spring`, 트랙 없음. 기존 수업의 상대 순서는 바뀌지 않는다.
- 규모는 이슈 예상(1~2수업, 약 8~12단계) 안의 2수업 9단계다.

## 쓰기 전 실험 (spring-boot-web 4.2.0 · H2 2.4.240 · Temurin 25.0.3)

- 웹 묶음 + `h2`로 컴파일 실행하면 `DriverManager.getConnection("jdbc:h2:./memo")`가 동작하고, 컨텍스트를 닫았다 켜도 파일의 행과 AUTO_INCREMENT 번호가 이어진다.
- `ResponseEntity.created(URI.create("/memos/1"))`의 Location은 상대 경로 그대로, `ServletUriComponentsBuilder`는 `http://127.0.0.1:포트/memos/1`이라 검사 코드가 앞부분을 떼고 비교한다(두 답 모두 통과).
- `jdbc:h2:mem:memo`는 표를 만든 연결이 닫히면 DB가 사라져 첫 저장부터 500이다(A1의 기록된 오답).
- 두 저장소를 모두 `@Repository`로 등록하면 MemoStore 빈이 둘이라 앱이 켜지지 않아 stdout이 비고 거절된다.
- B에서 테스트끼리 같은 DB를 쓰므로(앱마다는 새 파일) 다른 정답은 앞 테스트의 데이터에 기대지 않는 것만 골랐다(예: 목록 첫 제목 비교는 앞 테스트의 글이 먼저라 버리고, 본문의 번호로 주소 만들기를 택함).

## 실제 채점기 검증 (`validate_redesigned_lesson`, Windows 11 · Temurin 25.0.3)

앱과 같은 채점기로 실제 컴파일·실행했다(`evidence/*.validate.json`, `*.validate.log`). 스텝마다 준비 코드는 실패하고 정답은 통과한다. 흔한 오답은 거절되고, 다른 정답은 통과한다.

| 수업 | 스텝 | 거절된 오답 | 통과한 다른 정답 | 결과 | 시간 | lesson.json sha256 |
| --- | --- | --- | --- | --- | --- | --- |
| `rest-crud-persistence` | 5 | 8 | 8 | passed | 310초 | `564c3f4cfabafd31…` |
| `rest-api-test` | 4 | 6 | 4 | passed | 267초 | `6d212ea5752f5d6b…` |

오답의 예:
- A: 두 저장소 모두 등록, `jdbc:h2:mem:`, Location 없는 `status(201)`, 주소 번호 1 고정, `orElse(null)`(200 빈 본문), 없는 글에 400, 컨트롤러만 고침(목록이 빔), WHERE만 고침(없는 글 204).
- B: 실제 값을 기대값에 베끼기, 확인 지우기, `body().contains("title")`, 만들기 앞에서 restart, 남은 글 확인만, 404 확인만.

다른 정답의 예: `@Component`, `ServletUriComponentsBuilder`, `status(201).location(…)`, `Optional.map/orElse`, `isPresent`, 먼저 조회 후 404, `changed != 1`, 행 수를 변수로 받기, 다른 제목으로 만든 응답 확인, 목록 첫 제목 비교(B2), 변수 없이 바로 읽기, 본문 번호로 주소 만들기.

입력을 바꿔도 결과가 맞는지 스텝마다 입력 3개로 확인했다(재시작 위치, 요청 순서, 앱 순서, 버그 앱 조합).

## 해설 재생 (`tools/principles_lessons/record.py`)

`replay_lesson_outputs`로 재생했다(`evidence/*.replay.json`): A 5스텝·16답안, B 4스텝·10답안, 문제 없음. 기록은 `tools/principles_lessons/recorded/*.json`이다. 해설의 결과 문장(「재시작 뒤 목록은 빈 대괄호」, 「두 글 모두 200」, 「201이고 Location은 /memos/1, /memos/2」, 「9번은 500 Internal Server Error」, 「9번을 고쳤더니 200과 독서… 목록에는 수영 하나뿐」, 「1번을 지웠는데 목록이 빈 대괄호… 9번도 204」, 「운동이 남았어요. 9번은 아직 204」, 「기대 200, 실제 201」, 「실제 500으로 실패」, 「제목-빠짐 앱에서도 두 테스트가 통과」, 「기대 200, 실제 404」, 「WHERE-빠짐 앱은 실패… 없는-글-204 앱은 아직 통과」 등)은 녹화된 실제 출력과 대조했다. 도전 스텝의 중간 실행(반쯤 고친 상태)도 녹화 출력과 같다.

「조심하세요」 9개는 스텝마다 다르고, 각각 기록된 오답과 연결해 `narration-review.json`에 작성자 문맥 검토로 남겼다(사람 검토 아님).

## 회귀와 CI

- 로컬 cargo 테스트가 통과했다(`evidence/cargo-tests.log`): `lesson_registry`(130수업·1234스텝), `backend_journeys`(76), `bundled_courses`(java-backend 76), `content_updates`, `code_flow_policy`, `course_authoring_tests`, `library_sets`.
- `tools/test_*.py`는 4개만 실패한다: `test_lesson_classification`(KeyError 'aice'), `test_pandas_head_checker`, `test_plot_bar_checker`, `test_publish_principles_expansion`. 넷 다 #26 기록대로 main과 #47·#48·#51에서도 같게 실패하던 것이다.
- `build-kpc-course.py`는 통과했다.
- GitHub Actions(이 브랜치, 수동 실행):
  - Principles runtime 47710931861 성공. ubuntu 실제 엔진에서 `PASS rest-crud-persistence`, `PASS rest-api-test`.
  - Library sets runtime 47710934397 성공.
  - Player pilot 47710937202(core, `rest-*`): Windows와 macOS-intel 모두 「Check authored file-backed lesson cases」에서 `PASS rest-api-test`, `PASS rest-crud-persistence`. 두 job은 그 뒤 「Drive the native WebView through the production player」 단계에서 실패한다. #26 기록대로 #24·#26·#28·#30·#31 브랜치의 최근 player pilot에서도 모두 실패하던 단계로, 이 수업 때문이 아니다.

## 게시와 공개 앱 확인

- 게시 직전 최신 공개본을 다시 받았다: 라이브 `79566704`, 77수업(cors-origins는 다른 작업이 이미 뺀 상태), `evidence/live-before.course.json`. 그 상태를 그대로 두고 더했다.
- `--publish` 결과(`evidence/publish.log`):
  - `require_publishable`: 최신 공개 릴리스 v0.1.0-build.206이 `spring-boot-web`·`h2`를 고정해 통과했다.
  - 불변 태그 `rest-crud-persistence-1`·`rest-api-test-1`을 게시했다.
  - 라이브 커밋은 `891b1463`. 79수업, course.json sha256 `84a66966aca1…`.
- 공개본을 다시 받아 대조했다(`evidence/live-after.course.json`):
  - 기존 77수업의 참조·순서는 그대로다. cors-origins는 다시 들어가지 않았다.
  - 바뀐 필드는 `change_history`·`lesson_previews`·`lessons`·`scope_note` 네 개뿐이다.
  - 새 수업은 `sql-version-retry` 바로 뒤, `jpa-entity-lifecycle` 앞 69·70번째다.
  - 변경 이력 맨 앞 한 줄이 「REST 저장과 API 테스트 수업 두 개를 추가했어요.」다.
  - scope_note에 「REST 저장(201·404·204)과 실제 요청 API 테스트」가 들어갔다.
  - 공개 태그의 lesson.json sha256이 로컬 파일과 같다(`564c3f4c…`, `6d212ea5…`). 두 lesson.json은 `schema_version` 2다.
- 공개 앱 build.206(`%LOCALAPPDATA%/Programs/MolipQuest3`)을 실행했다. 텔레메트리의 이번 `app.start`는 `app.build` 206이다. 자바 백엔드 과정 Spring 목록에 다음이 보인다(접근성 트리):
  - 「수업 69 · REST와 저장 · 다시 켜도 남는 글」: 선택, `rest-crud-persistence-1`, 선수 입력 검증과 오류 응답·JDBC·H2, 필수 문제 0/5.
  - 「수업 70 · API 테스트 · 일부러 깨 보면 보이는 것」: 선택, `rest-api-test-1`, 선수 REST와 저장·작은 테스트, 필수 문제 0/4.
- 앱이 오너 실계정으로 로그인돼 있어 수업을 열거나 실행·제출하지 않고 닫았다. 계정 진도를 남기지 않기 위해서다. 채점 통과는 위의 실제 채점기 검증과 CI 실제 엔진으로 확인했다. 해설 음성·강조 동기는 앱에서 들어 보지 않았다.
- build.203: `release_names`로 확인하니 build.203도 `h2`·`spring-boot-web`을 고정하고 schema 1~4를 받는다. 두 수업은 schema 2라 받을 수 있다.
