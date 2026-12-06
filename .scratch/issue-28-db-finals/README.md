# 이슈 #28 DB 마무리(엔진 차이·생성 키·버전 열·재시도) — 검증 근거

상위: #10 분할 계획(PR #20의 `.scratch/issue-10-backlog-split/`). 2026-12-06 오너 위임 결정으로 사람 검토 없이 진행했다. 옛 초안(`mysql-differences`, `jdbc-simpledb`)은 원본이 없어 새로 작성했다.

## 수업

| 키 | 제목 | 스텝 | 런타임 |
| --- | --- | --- | --- |
| `sql-engine-differences` | 같은 SQL, 다른 엔진 · MySQL과 PostgreSQL이 다르게 답해요 | 6 (마지막은 도전) | `docker`: MySQL 8.4 + PostgreSQL 18 Compose, `mysql-connector-j` + `postgresql-jdbc` (소스 실행기) |
| `sql-version-retry` | 버전 열과 재시도 · 덮어쓰기를 들키게 해요 | 5 (마지막은 도전) | `docker`: PostgreSQL 18, `postgresql-jdbc` |

- 원본 모듈: `tools/principles_lessons/q1_engine_differences.py`, `q2_version_retry.py`. `make.py`의 `MODULES`·`LATER_ORDER`에 더했다(principles-runtime CI가 실제 엔진으로 검증).
- A 흐름: 같은 Main.java가 두 엔진에 차례로 접속하고 줄마다 엔진 이름을 붙인다(한 엔진의 결과를 다른 엔진의 결과로 보이지 않게). 대소문자 비교(콜레이션, MySQL 3명 vs PostgreSQL 1명 → 양쪽 LOWER) → 생성 키(요청 없으면 MySQL `S1009` 오류·PostgreSQL 빈 결과 → `RETURN_GENERATED_KEYS`, MySQL Connector/J 첫 사용) → SQLSTATE(MySQL 23000 vs PostgreSQL 23505 → 분류 `23`) → MySQL 경고(0 나누기 NULL+경고 22012 vs PostgreSQL 오류 22012 → `p.getWarnings()`) → 격리 기본값(MySQL RR vs PostgreSQL RC → 명시) → 도전: 가입 번호와 중복 거절.
- B 흐름: 버전 조건 UPDATE(+bind) → 영향 행 수로 충돌 알림 → 0행이면 다시 읽고 재시도 → REPEATABLE READ 직렬화 실패 40001만 rollback 뒤 재시도 → 도전: 세 사람의 메모. #26 JPA `@Version`의 선행 원리. 실행 순서는 준비 코드가 고정(스레드·sleep 없음, 원칙 6·content-rules 동시성 항목).
- 공통 SQL은 다시 가르치지 않는다. 프로시저·트리거·PL/pgSQL·RLS·Supabase는 범위 밖.
- 학생 수정은 스텝마다 1~3줄. 코드 흐름 보기는 쓰지 않는다(Docker 실습은 추적 불가, 원칙 10).
- 배치: `docker-compose-db` 바로 뒤에 A, 그 뒤에 B. 선수 A = `sql-tables-constraints`, `java-jdbc`, `sql-isolation-locks`, `docker-compose-db` / B = `java-jdbc`, `sql-isolation-locks`. 기존 수업의 상대 순서는 바뀌지 않는다.

## 실제 엔진 확인 (MySQL 8.4.13 · PostgreSQL 18.6 · Connector/J 26.10.0 · pgjdbc 42.7.13)

수업을 쓰기 전에 실험으로 확인한 엔진 차이(해설의 결과 문장은 모두 이 실제 출력이다):

- `name='kim'`: MySQL 3(Kim·kim·KIM, `utf8mb4_0900_ai_ci`), PostgreSQL 1. `ILIKE`는 MySQL 42000.
- 생성 키 미요청: MySQL `Generated keys not requested`(SQLSTATE S1009), PostgreSQL 빈 ResultSet. 요청 시 MySQL 키 열 이름은 `GENERATED_KEY`라 `getLong("id")`는 42S22, PostgreSQL은 행 전체를 돌려준다.
- 중복: MySQL `SQLIntegrityConstraintViolationException` 23000/1062, PostgreSQL `PSQLException` 23505(그 예외 클래스가 아님). 너무 긴 값은 둘 다 22001.
- `SELECT ?/?`(0): MySQL NULL + 문장 경고 22012/1365(`ResultSet.getWarnings()`는 null), PostgreSQL 오류 22012.
- 격리 기본값: MySQL 4(REPEATABLE READ), PostgreSQL 2(READ COMMITTED). 트랜잭션 중간 `setTransactionIsolation`은 PostgreSQL 25001, MySQL은 다음 트랜잭션에 적용.
- 거절된 INSERT도 두 엔진 모두 자동 번호를 하나 쓴다(도전의 kim 4번).
- PostgreSQL RR: B가 읽은 뒤 A가 확정하면 B의 UPDATE 40001, rollback 없이 다음 문장은 25P02, CHECK 위반 23514.

## 실제 채점기 검증 (`cargo run --example validate_redesigned_lesson`)

| 키 | lesson sha256 | 스텝 | 거절 오답 | 통과 대안 정답 | 시간 |
| --- | --- | --- | --- | --- | --- |
| sql-engine-differences | `b2e7ed7ebf3a…` | 6 | 12 | 6 | 1365s |
| sql-version-retry | `ad9578be8663…` | 5 | 9 | 5 | 561s |

결과 파일: `evidence/*.validate.json`(`passed: true`). 시작 코드는 모든 스텝에서 실패하고 정답은 통과한다(여러 입력).

기록된 오개념 오답(실제 실행에서 거절): ILIKE(MySQL 42000), 열만 LOWER(LEE 입력에서 PostgreSQL 0명), 키를 열 이름 id로 읽기(MySQL 42S22), MAX(id)로 번호 읽기(뒤 가입자 번호), 예외 클래스로 중복 판단(PostgreSQL에서 23505 오류), 모든 오류를 거절로(22001 숨김), `r.getWarnings()`(MySQL 단가 0), READ COMMITTED로 맞추기, 트랜잭션 중간 격리 설정(PostgreSQL 25001), 도전의 한쪽만 고치기·모든 오류 거절 / 저장 직전 버전 다시 읽기(덮어씀), 버전 1 고정, 충돌을 catch로 기대, 항상 충돌, 저장 전마다 다시 읽기(충돌 숨김), 모든 오류 재시도(23514 반복 후 포기), rollback 없이 재시도(25P02), 도전의 한쪽만 고치기.
대안 정답: UPPER, `new String[] {"id"}`, `Set.of("23000","23505")`, 경고로 새 SQLException, `SET TRANSACTION ISOLATION LEVEL`, 도전의 코드 집합 / 조건 순서, `rows > 0`, 중괄호, `equals` 순서, 따로 읽어 새 Memo.

## 해설 재생 (`tools/principles_lessons/record.py`)

`replay_lesson_outputs`로 재생했다(`evidence/*.replay.json`): A 6 스텝 18 답안, B 5 스텝 14 답안, 문제 없음. 기록은 `tools/principles_lessons/recorded/*.json`. 해설의 결과 문장(「MySQL은 3명, PostgreSQL은 1명」, 「MySQL 오류 42000」, 「park 번호 4」, 「거절된 park가 번호를 써 kim 4번」, 「B는 0행」, 「시도 2번」, 「본 재고 4」 등)은 녹화된 실제 출력과 한 줄씩 대조했다. A 스텝 1·B 도전은 흔한 실수를 실제로 쳐서 실행한 뒤 고친다.

말하는 문장은 45자 이내로 맞췄다. 「조심하세요」 11개는 스텝마다 다르고, 각각 기록된 오답과 연결해 `narration-review.json`에 작성자 문맥 검토로 남겼다(사람 검토 아님).

## 회귀 검사 (로컬, Windows 11 · Temurin 25.0.3 · Docker 29.8.1)

- `cargo test --test lesson_registry --test backend_journeys --test bundled_courses --test content_updates --test code_flow_policy`, `--lib course_authoring_tests`, `--lib library_sets`: 모두 통과(`evidence/cargo-tests.log`). 개수(자바 과정 65→67, 등록 수업 119→121, 스텝 1171→1182)를 갱신했다.
- `tools/test_*.py`: 이 브랜치 4건 실패, 같은 시점 `origin/main` 4건 실패(`test_lesson_classification`, `test_pandas_head_checker`, `test_plot_bar_checker`, `test_publish_principles_expansion`). 이 브랜치에만 있는 실패는 없다(처음 보인 `test_lesson_registry`·`test_narration_openings`의 개수는 121·1182로 맞췄다).

## CI (`jhs512/lesson-28-db-finals`)

- Principles runtime validation 47679992867: 성공. ubuntu-24.04 실제 엔진에서 `PASS sql-engine-differences`, `PASS sql-version-retry`(기존 20수업도 모두 PASS).
- Library sets runtime validation 47679996195: 성공(windows-latest·macos-15·ubuntu-24.04 탐침).
- Player pilot validation(core, `sql-*`) 47680004659 → 개수 수정 뒤 47683454507: 세 플랫폼 실패. 첫 실행의 macos-15-intel 실패는 이 브랜치의 낡은 개수(`test_lesson_registry` 119)였고 고친 뒤 그 단계를 지났다. 남은 실패는 macos-15 `engineer_c_arrays` 오답 가드, windows·macos-15-intel 네이티브 WebView 구동 종료로, #23(PR #44)·#21 PR과 main에서도 실패한 단계다. 앞 단계가 실패해 `sql-*` 수업 사례 단계는 실행되지 않았다. macOS·Windows CI에서 이 두 수업의 채점은 확인하지 못했다(Windows는 로컬 validate로 확인).

## 게시 (2026-12-07, 코디네이터 재개 지시 후)

- 게시 도구: `tools/publish-db-finals-lessons.py`(공용 `publish_file` 경유, `require_publishable` 게이트, 범위 병합 `scoped_difference`). scope_note는 「…을/를 제공해요.」 앞에 「MySQL·PostgreSQL 엔진 차이와 버전 열·재시도」만 끼워 넣고, 그 밖의 변화가 있으면 멈춘다.
- 옛 앱 build.203의 schema 5 수업 거절 조사로 한때 보류했다. 두 lesson.json은 schema_version 2라 재개 지시를 받았다.
- 게시 직전 라이브 course.json: 커밋 f8d74a20 기준 71수업(cors-origins 포함), 파일 sha256 `07cacf9e37e651f6…`(`evidence/live-before.course.json`). 드라이런 71→73, 바뀌는 필드 `change_history`·`lesson_previews`·`lessons`·`scope_note`뿐.
- `require_publishable`: 최신 공개 릴리스 v0.1.0-build.206이 `mysql-connector-j`·`postgresql-jdbc`를 고정해 통과.
- `--publish` 결과(`evidence/publish.log`): 불변 태그 `sql-engine-differences-1`·`sql-version-retry-1` 게시, 라이브 커밋 `854c77f7`, 73수업, course.json sha256 `3e44e39739e181b8…`.
- 공개본을 다시 받아 대조했다(`evidence/live-after.course.json`). 기존 71수업의 참조·순서는 그대로(cors-origins 유지), 바뀐 필드는 위 네 개뿐, 새 수업은 `docker-compose-db` 뒤 66·67번째, 변경 이력 맨 앞 두 줄이 새 수업, 공개 태그의 lesson.json 바이트가 로컬 파일과 같고 sha256이 참조와 같다(`b2e7ed7e…`, `ad9578be…`).
- 공개 앱 v0.1.0-build.206: 설치 파일 sha256 `d312a5ee…`이 SHA256SUMS와 일치, 설치 후 실행. 자바 백엔드 과정의 DB 분류에 「수업 66 · 같은 SQL, 다른 엔진 …」(선택, sql-engine-differences-1, 네 선수 학습, 필수 문제 0/6)과 「수업 67 · 버전 열과 재시도 …」(선택, sql-version-retry-1, 두 선수 학습, 0/5)이 보인다(`evidence/app-build206-db-list.png`).
- 앱 안에서 수업을 열어 실행하지는 않았다. 앱이 오너 실계정으로 로그인돼 있어 진도를 남기지 않으려 했고, 「학습 시작」 버튼은 접근성 트리에서 중복 요소라 물리 입력(headed) 없이 누를 수 없었다. 수업 링크(`molipquest://open?…`)는 실행 중인 앱에서 「코스와 수업 링크를 확인하세요」로 열리지 않았다. 채점은 같은 앱 채점기(`validate_redesigned_lesson`)로 로컬 Windows에서 확인했다. 해설 음성·강조 동기도 앱에서 들어 보지 않았다.
