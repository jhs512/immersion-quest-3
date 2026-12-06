# 이슈 #26 JPA와 트랜잭션 경계·낙관적 락 — 검증 근거

상위: #10 분할 계획(PR #20의 `.scratch/issue-10-backlog-split/`). 2026-12-06 오너 위임 결정으로 사람 검토 없이 진행했다. 옛 초안은 원본이 없어 새로 작성했다. 최신 `origin/main`(4c7a854a) 위에 선수 수업 브랜치 #47(spring-boot-first·spring-rest-validation)과 #48(sql-engine-differences·sql-version-retry)을 병합하고 그 위에서 만들었다. 공유 파일은 `make.py --only`로 다시 만들어 병합했다(그때 빠진 #48의 해설 검토 기록 11건은 `make.py --review`로 되살렸다).

## 수업

| 키 | 제목 | 스텝 | 런타임 |
| --- | --- | --- | --- |
| `jpa-entity-lifecycle` | JPA · 객체를 바꿨는데 UPDATE가 나가요 | 6 (마지막은 도전) | 전부 `java_libraries` + `spring-boot-jpa`(컴파일 실행, H2 메모리) |
| `jpa-query-cost` | 조회 횟수 · 관계를 늘리면 쿼리가 몇 번 나가나요 | 5 (마지막은 도전) | 같음 |
| `spring-transaction-boundary` | @Transactional · 언제 되돌리고 언제 안 되돌리나요 | 6 (마지막은 도전) | 같음 |

- 원본 모듈: `tools/principles_lessons/r1_jpa_entity_lifecycle.py`, `r2_jpa_query_cost.py`, `r3_transaction_boundary.py`, 공용 검사 코드 `jpa_common.py`. `make.py`의 `MODULES`·`LATER_ORDER`에 더했다. 게시 도구 `tools/publish-jpa-tx-lessons.py`.
- 형식: 세 lesson.json 모두 `schema_version` 2(옛 앱 build.203도 받는 형식). 게시 도구가 4 이하인지 따로 확인한다.
- 채점: Main.java 아래 검사 코드(`SqlLog`, 학생은 고치지 않음)가 Hibernate `StatementInspector`로 DB에 나가는 SQL을 `Sql.watch()`~`Sql.done()` 사이에서 한 줄씩 stdout에 찍고 「쿼리 N번」을 센다. 스프링 부트 로그는 stderr라 채점에 들어가지 않는다. 그래서 판정 근거는 로그 문구가 아니라 프로그램 stdout의 **쿼리 수·SQL 종류, 다시 읽은 DB 값(제목), 남은 행, 좋아요 수·버전 값**이다. IN 목록의 물음표는 배치 크기마다 길이가 달라 `(?, …)`로 줄였다.
- 흐름 A: `@Entity` 없음 → Not a managed type, 붙이면 INSERT(1) → 트랜잭션 밖 두 조회는 SELECT 2번·false, 안은 1번·true(2) → 밖에서 바꾸면 UPDATE 없음, 안에서 바꾸면 출력 뒤 커밋 때 UPDATE(3) → 같은 트랜잭션 JDBC 읽기가 flush 전 옛 제목, `flush()` 뒤 새 제목(4) → 트랜잭션 밖에서 고친 객체는 쿼리 0번, `save`로 SELECT+UPDATE(merge)(5) → 도전: merge 반환 객체 + flush(6).
- 흐름 B: fetch 없는 `@ManyToOne`(기본 EAGER)이 제목만 읽어도 작성자마다 SELECT → LAZY로 1번(1) → LAZY 작성자를 트랜잭션 밖에서 읽으면 LazyInitializationException, 안에서는 처음 만나는 작성자마다 SELECT(N+1)(2) → `join`은 메모 열만, `join fetch`는 작성자 열까지 1번(3) → `@OneToMany` 목록의 작성자별 SELECT를 `@BatchSize`로 IN 한 번(4) → 도전: 두 방향 함께, 작성자 1·3·5명 입력에서 1번·2번(5).
- 흐름 C: `@Transactional` 없으면 빈 제목 실패 뒤 앞 저장이 남음, 붙이면 남지 않고 서비스가 `MemoService$$SpringCGLIB$$0`(1) → 같은 클래스 안 호출(`importAll`→`addAll`)은 프록시인데도 남음, 바깥 메서드에 붙여 해결(2) → 체크 예외는 기본 커밋, `rollbackFor`(3) → `@Version` 없으면 두 사람 좋아요가 1개·버전 null, 붙이면 `… where id=? and version=?`와 B 충돌·버전 1(4) → 충돌 뒤 다시 읽어 재시도로 좋아요 2개·버전 2(5) → 도전: 바깥 메서드 + rollbackFor(6). 「@Transactional이 모든 실패를 되돌린다」고 가르치지 않는다(3·6의 반례).
- 두 사람의 저장 순서는 준비 코드가 고정(스레드·sleep 없음). 학생 수정은 스텝마다 1~3줄. 웹 없음. 코드 흐름 보기는 쓰지 않는다(`java_libraries`는 추적 불가, 원칙 10).
- 자리: `sql-version-retry` 바로 뒤에 A·B·C. 선수: A = `spring-boot-first`, `sql-transactions`, `java-jdbc` / B = `jpa-entity-lifecycle`, `sql-join-group` / C = `jpa-entity-lifecycle`, `sql-isolation-locks`, `sql-version-retry`. 분류 `spring`. 기존 수업의 상대 순서는 바뀌지 않는다.
- 이슈 후보 키 중 `jpa-optimistic-lock`은 수업 C의 둘째 챕터로 넣었고, `schema-migration`은 필요가 확인되지 않아 만들지 않았다(이슈 문구대로 #28 또는 별도). 규모는 이슈 예상(약 18~22단계)보다 조금 적은 17단계다.

## 쓰기 전 실험 (spring-boot-jpa 4.2.0 · Hibernate 7.4.15 · H2 2.4.240 · Temurin 25.0.3)

- 지연 로딩 프록시는 필드 직접 접근이면 `null`(초기화 안 됨)이라 B의 엔티티는 getter로 읽는다.
- Hibernate 7은 컬렉션 페치 조인 + 페이지 나누기를 서브쿼리 `offset … fetch first`로 SQL에서 처리해 메모리 페이징 함정이 재현되지 않아 다루지 않았다.
- `@ManyToOne(EAGER)`와 `join`(fetch 없음)은 둘 다 작성자마다 SELECT, `join fetch` 1번, `@BatchSize` 2번.
- `@Version` 없이 B의 merge는 값이 같아 UPDATE조차 보내지 않는다(A의 좋아요가 사라진 결과만 남음). 해설 문장을 이 실제 출력에 맞췄다.
- 체크 예외 `@Transactional` 커밋, 같은 클래스 안 호출 무시, 서비스 클래스 이름 `MemoService$$SpringCGLIB$$0`.

## 실제 채점기 검증 (`cargo run --example validate_redesigned_lesson`, Windows 11 · Temurin 25.0.3)

앱과 같은 채점기로 실제 컴파일·실행했다(`evidence/*.validate.json`, `*.validate.log`). 스텝마다 준비 코드는 실패하고 정답은 통과한다. 흔한 오답은 거절되고, 다른 정답은 통과한다.

| 수업 | 스텝 | 채점 입력 | 거절된 오답 | 통과한 다른 정답 | 결과 | 시간 | lesson.json sha256 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `jpa-entity-lifecycle` | 6 | 13 | 7 | 6 | passed | 221초 | `eb730f7dc094…` |
| `jpa-query-cost` | 5 | 15 | 6 | 5 | passed | 256초 | `cd062c9dabea…` |
| `spring-transaction-boundary` | 6 | 16 | 6 | 7 | passed | 283초 | `303a2a450ba6…` |

오답의 예:
- A: `@Table`만 붙이기, 트랜잭션 밖에서 `readTwice`, 트랜잭션 밖에서 `save`, `flush` 대신 `save`, 다시 찾기만 하기.
- B: EAGER 그대로 두기, fetch 없는 `join`, 컬렉션을 EAGER로.
- C: `@Transactional`을 static main에 붙이기, 안쪽 메서드에만 붙이기, 예외 대신 `return`, `seenByB` 다시 저장하기.

다른 정답의 예: `saveAndFlush`, `optional = false`, 별칭 바꾸기, 배치 크기 10·50, 클래스 단위 `@Transactional`, `rollbackFor = Exception.class`, `Integer` 버전, `ifPresent`.

입력을 바꿔도 결과가 맞는지 확인했다. B는 작성자 1·3·5명, C는 중간 실패·모두 성공·둘째 실패 입력으로 돌렸다.

## 해설 재생 (`tools/principles_lessons/record.py`)

`replay_lesson_outputs`로 재생했다(`evidence/*.replay.json`): A 6스텝·13답안, B 5스텝·11답안, C 6스텝·13답안, 문제 없음. 기록은 `tools/principles_lessons/recorded/*.json`이다. 해설의 결과 문장(「Not a managed type」, 「SELECT 두 번, false」, 「객체의 제목을 출력한 다음에 UPDATE」, 「JDBC는 옛 제목」, 「쿼리는 0번」, 「작성자 SELECT가 세 번, 쿼리 4번」, 「LazyInitializationException」, 「w1_0.name까지, 쿼리 1번」, 「in 조건, 쿼리 2번」, 「SpringCGLIB」, 「and version=?」, 「좋아요 2개, 버전 2」 등)은 녹화된 실제 출력과 대조했다. 도전 스텝의 중간 실행(반쯤 고친 상태)도 녹화 출력과 같다.

말하는 문장은 45자 이내로 맞췄다. 「조심하세요」 17개는 스텝마다 다르고, 각각 기록된 오답과 연결해 `narration-review.json`에 작성자 문맥 검토로 남겼다(사람 검토 아님).

## 회귀와 CI

- 로컬 cargo 테스트가 통과했다(`evidence/cargo-tests.log`): `lesson_registry`(128수업·1225스텝), `backend_journeys`(74), `bundled_courses`(java-backend 74), `content_updates`, `code_flow_policy`, `course_authoring_tests`, `library_sets`.
- `tools/test_*.py`는 4개만 실패한다: `test_lesson_classification`, `test_pandas_head_checker`, `test_plot_bar_checker`, `test_publish_principles_expansion`. 넷 다 main과 #47·#48에서도 같게 실패하던 것이다.
- `build-kpc-course.py`는 통과했다.
- GitHub Actions:
  - Library sets runtime 47693168585 성공.
  - Principles runtime 47693165834 성공. ubuntu에서 세 수업 PASS.
  - Player pilot 47693171357:
    - Windows와 macOS-intel에서 `jpa-entity-lifecycle`·`jpa-query-cost`가 PASS했다.
    - 두 플랫폼 모두 45분 제한에 걸려 C 수업까지 가지 못했다.
    - macOS-15는 원래 있던 `engineer_c_arrays` 검사에서 실패했다.
  - Player pilot 47698886894(C 수업만):
    - Windows와 macOS-intel에서 `PASS spring-transaction-boundary`(6스텝 통과).
    - Windows 첫 시도는 관계없는 `java_prepared_values` 테스트에서 「JDK 버전 확인 시간이 초과됐어요」로 멈춰 그 job만 다시 돌렸다.
    - 두 job은 그 뒤 「Drive the native WebView through the production player」 단계에서 오류 메시지 없이 실패한다. 이 단계는 #24·#28·#30·#31 브랜치의 최근 player pilot에서도 모두 실패해, 이 수업 때문이 아니라 원래 있던 문제다.

## 게시와 공개 앱 확인

- 게시 직전 최신 공개본을 다시 받았다: 라이브 `d2291967`, 73수업, course.json sha256 `3e44e397…` (`evidence/live-before.course.json`). #30 게시는 그 사이 없었다.
- `--publish` 결과(`evidence/publish.log`):
  - `require_publishable`: 최신 공개 릴리스 v0.1.0-build.206이 `spring-boot-jpa`를 고정해 통과했다.
  - 불변 태그 `jpa-entity-lifecycle-1`·`jpa-query-cost-1`·`spring-transaction-boundary-1`을 게시했다.
  - 라이브 커밋은 `d60d39c3`. 76수업, course.json sha256 `22da5d30…`.
- 공개본을 다시 받아 대조했다(`evidence/live-after.course.json`):
  - 기존 73수업의 참조·순서는 그대로다.
  - 바뀐 필드는 `change_history`·`lesson_previews`·`lessons`·`scope_note` 네 개뿐이다.
  - 새 수업은 `sql-version-retry` 바로 뒤 68·69·70번째다.
  - 변경 이력 맨 앞 한 줄이 「JPA와 트랜잭션 경계 수업 세 개를 추가했어요.」다.
  - scope_note에 「JPA 엔티티·조회 횟수와 @Transactional 경계·낙관적 락」이 들어갔다.
  - 공개 태그의 lesson.json sha256이 로컬 파일과 같다(`eb730f7d…`, `cd062c9d…`, `303a2a45…`).
  - 세 lesson.json은 `schema_version` 2다.
- 공개 앱 build.206(`%LOCALAPPDATA%/Programs/MolipQuest3`)을 실행했다. 텔레메트리의 이번 `app.start`는 `app.build` 206이다. 자바 백엔드 과정 Spring 분류에 다음이 보인다(접근성 트리):
  - 「수업 68 · JPA · 객체를 바꿨는데 UPDATE가 나가요」: 선택, `jpa-entity-lifecycle-1`, 선수 Spring Boot·트랜잭션·JDBC, 필수 문제 0/6.
  - 「수업 69 · 조회 횟수 · 관계를 늘리면 쿼리가 몇 번 나가나요」: `jpa-query-cost-1`, 선수 JPA·JOIN·집계, 0/5.
  - 「수업 70 · @Transactional · 언제 되돌리고 언제 안 되돌리나요」: `spring-transaction-boundary-1`, 선수 JPA·격리·잠금·버전 열과 재시도, 0/6.
- 앱이 오너 실계정으로 로그인돼 있어 수업을 열거나 실행·제출하지 않고 닫았다. 계정 진도를 남기지 않기 위해서다. 채점 통과는 위의 실제 채점기 검증과 CI 실제 엔진으로 확인했다. 해설 음성·강조 동기는 앱에서 들어 보지 않았다.
- build.203: 세 수업은 schema 2이고 build.203의 `library_sets`도 `spring-boot-jpa`를 고정한다. 다만 라이브 과정에 이미 들어 있는 schema 5 CORS 수업(#31) 때문에 build.203은 이 과정 전체를 거절한다(#47에서 확인). build.206으로 업데이트하면 된다.
