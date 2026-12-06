# #12 남은 과정의 선택형 → 코딩 전환: 범위와 계획

Status: needs-decision (계획 보고, 봇 확인 전 제작 시작 안 함)
Issue: jhs512/immersion-quest-3#12 · 기준 origin/main fe496069 · 확인일 2026-12-06

## 1. 범위 확인 (공개 course.json@main → pin된 lesson.json@revision tag)

재현: `python .scratch/coding-conversion-aice-engineer/count_published.py <빈 폴더>`
147개 pin 모두 sha256 일치. "선택형" = 단계에 `interaction`(choice·fill·fill_fields·order)이 있는 것.

| 과정 | 수업 | 전체 단계 | 선택형 | 종류 |
|---|---|---|---|---|
| 백엔드 (mq3-course-redesigned-java-backend) | 61 | 555 | **0** | — |
| AICE Associate | 24 | 228 | **7** (6수업) | choice 7 |
| 정보처리기사 실기 | 62 | 694 | **180** (14수업) | choice 128 · fill 42 · fill_fields 10 |
| 기타 | 앱이 아는 공개 과정은 위 3개뿐 (`src/bundled_courses.rs` REPOSITORIES) | | 0 | |

- 백엔드 0 확인. 이슈 댓글의 "40수업 332단계"보다 커진 것은 이후 bash·network·docker·rust·web 수업이 추가된 것이고, 추가분도 0이다.
- 이슈 본문 표(AICE 170·정처기 324)에서 많이 줄었다. 이후 커밋(`f441002c` 등)이 상당수를 이미 전환했다.
- 정처기 공개 과정은 62수업인데 앱 번들(`courses/redesigned-courses/engineer-practical.json`)은 30수업이다. 남은 14수업은 모두 저장소 `courses/redesigned/<key>.json`에 있고 공개본과 바이트가 같다(새로 추가된 32수업은 이미 코딩형이며 0개).
- 이전 작업 브랜치(`codex/coding-conversions-20261026`, `feat/coding-tasks-trace-reset-20261029`, `feat/engineer-coding-publish-20261030`)는 모두 main에 들어가 있어 이어받을 미병합 작업이 없다.
- 단계별 전체 목록(제목·종류·현재 정답): `remaining-steps.md`.

## 2. 앱 런타임 (새 런타임 없이 가능한지)

| 필요 | 앱 지원 | 근거 |
|---|---|---|
| Python + pandas·scikit-learn (+checker) | 지원 | AICE 220단계가 이미 python+checker. `docs/learning-runtime.md` ml-env |
| Python 표준 라이브러리 (hashlib, html, sqlite3, ipaddress) | 지원 | 정처기 176단계가 python+checker |
| SQL | **SQLite만** (rusqlite 메모리 DB, `src/sql_practice.rs`) | GRANT/REVOKE 같은 DCL은 SQLite에 없음 |
| 웹 (HTML/JS + web_checks: attribute·click·count·fill·press·reload·text) | 지원 | `assets/web-runner.cjs`, 백엔드 web 63단계 |
| PostgreSQL 등 실제 권한 시스템 | **미지원** | 앱 변경 필요 → 이번 범위 밖 |

→ PostgreSQL을 요구하는 engineer-sql-change 9·10(GRANT/REVOKE)만 실제 엔진으로 실행할 수 없다. 기존 선례(`engineer-sql-schema-dml`의 "회수된 사람이 준 권한까지 회수" Python 모형)처럼 권한 표를 Python으로 모형화해 전환하는 것을 제안한다. 실제 GRANT 문을 실행시키려면 앱에 PostgreSQL 런타임이 필요하다(앱 변경, 별도 결정).

## 3. AICE 계획 (7단계, 전부 Python + pandas/sklearn, 앱 지원)

각 단계는 새 단계 ID, 수업마다 새 immutable revision. 앞 단계의 준비 코드를 이어 받지 않고 자기 준비 자료로 시작한다. checker는 준비값을 바꾼 자료로도 실행한다.

| 수업 | # | 현재(choice) | 전환 과제 (학생이 1~3줄 수정) | 흔한 오답(거절) |
|---|---|---|---|---|
| aice-selection | 9 | 양의 상관 = 원인? | `df["distance"].corr(df["minutes"])`를 계산해 부호로 "함께 커져요/함께 작아져요/관계 약함"을 출력. 바꾼 자료(음의 상관)로도 채점. 원인 아님은 해설의 「조심하세요」 | 상관 계산 없이 문자열 고정 출력, `cov` 사용 |
| aice-quality | 5 | 전부 빈 열을 중앙값으로? | 결측만 있는 열이면 `median()`이 NaN임을 출력으로 보고, `notna().sum()==0`이면 채우지 않고 "측정값 없음"을 출력하는 분기 추가. 일부만 빈 자료로도 채점 | 무조건 `fillna(median)`, `fillna(0)` |
| aice-quality | 9 | 범위 밖 = 무조건 삭제? | 범위 밖 행을 지우는 `df[...]` 필터를 `df["review"] = ...` 표시 열로 바꿔 행 수 유지 + 표시 개수 출력 | 행 삭제(dropna/필터) |
| aice-regression | 6 | 실행 성공 = 타당한 예측? | 예측 전에 `distance <= 0` 입력을 거절(목록 출력)하고 나머지만 `predict`. 음수 예측이 사라지는지 확인 | 결과를 `clip(0)`/`abs`로 덮기 |
| aice-models | 7 | 중요도 = 원인? | 같은 정보를 두 단위로 넣은 열(km·m)에 중요도가 나뉘는 것을 출력하고, 두 열의 `feature_importances_` 합을 구해 하나로 합친 값 출력. 원인 아님은 해설 | 큰 쪽 하나만 출력 |
| aice-tuning | 7 | 최종 테스트로 계속 선택? | 테스트 점수로 고르는 루프를 검증(cross_val_score/검증 세트) 점수로 고르게 바꾸고 테스트는 마지막 1번만 평가. checker가 AST로 테스트 사용 1회·선택 값 확인 | 테스트로 선택 유지, 테스트 여러 번 평가 |
| aice-training | 2 | 훈련↓ 검증↑ 판단 | 준비된 history(dict)의 `val_loss` 최솟값 epoch을 찾아 출력(`np.argmin`+1)하고 그 뒤로 악화를 표시. 다른 history로 채점. TF 실행 불필요 | 훈련 loss 최솟값, 마지막 epoch |

검증(수업별): 시작 코드 실패 · 정답 통과 · 위 오답 거절 · 다른 올바른 풀이 통과 · 바꾼 준비값 통과를 `tests/lesson-cases/<key>.json` + `cargo run --example validate_redesigned_lesson`로 실제 실행. 해설은 `python tools/narrate.py`로 바뀐 미션만 재생성, `python tools/build-kpc-course.py` 통과.

## 4. 정보처리기사 계획 (180단계·14수업)

런타임: 전부 Python(표준 라이브러리) + checker, UI는 web, SQL 권한 2단계는 Python 모형. 새 런타임 불필요. 형식 선례: `engineer-os` 15번(SJF·FIFO를 코드로 추적), `engineer-sql-schema-dml`(권한 회수 모형), 각 이론 수업의 코딩 짝 수업(`*-practice`, `*-code`, `*-layers`, `*-attacks`, `*-auth`, `*-operations`).

| 수업 | 선택형 | 전환 방식 |
|---|---|---|
| engineer-requirements | 9/9 | 요구를 코드로 검사: 모호한 요구 → 측정 조건 함수(응답 ≤ 1초)로 바꾸기, 기능/비기능 분류 사전 채우기, 상충 규칙 하나로 합치기, 요구–테스트 추적표(dict)에서 빈 연결·변경 영향 찾기 |
| engineer-sql-change | 2/11 | GRANT/REVOKE를 Python 권한 표 모형으로: 조회 권한만 추가, 회수 후 자료는 남고 권한만 사라짐을 출력 (실제 PostgreSQL 미지원) |
| engineer-db-storage | 19/19 | 정규화: 함수 종속을 dict로 주고 후보키 최소성 검사·부분/이행 종속 분해 함수를 고치기, 4NF/5NF는 투영·자연조인으로 가짜 조합 생기는지 코드로 확인. 인덱스·뷰·트리거·프로시저는 Python `sqlite3`로 실제 생성(SQLite가 지원하는 VIEW·TRIGGER·INDEX·EXPLAIN QUERY PLAN) |
| engineer-os | 14/15 | 계산형(FCFS·SJF·RR 대기·반환시간, 페이지/오프셋, 물리주소, FIFO·LRU 부재)을 각각 1~3줄 수정 코드로. 교착 4조건·회피는 자원 할당 그래프 순환 검사·은행원 안전 순서 코드 |
| engineer-network | 14/15 | `ipaddress` 또는 비트 연산으로 프리픽스·주소 수·마지막 주소·호스트 수·마스크·서브넷 분할·/31 예외 계산. TCP 스트림/UDP 경계·DNS·다음 홉은 작은 모형(바이트 버퍼 분할, 최장 일치 라우팅 표) |
| engineer-ui | 9/9 | web 런타임: label 연결(attribute), 오류 메시지 위치·aria, 키보드 이동(press Tab), 검토/확정 상태 텍스트, 뒤로 가도 입력 유지(fill→click→text) |
| engineer-design | 28/28 | UML 관점 4단계는 같은 요청을 클래스 관계 dict/호출 순서 목록/상태 전이표로 코드화. GoF 23패턴은 패턴마다 1~3줄을 채워 그 패턴의 동작을 완성(예: 서브클래스 `create()` 재정의, 어댑터 메서드 이름 맞추기). 이름 맞히기 대신 동작을 채점 |
| engineer-server | 23/23 | 결합도 6종·응집도 7종: 같은 모듈 쌍을 목표 형태로 고치기(예: 레코드 전체 대신 필요한 값만 넘겨 자료 결합으로) + checker가 AST로 전달 인자·전역 접근 확인. 배치 재처리는 처리 ID 집합으로 중복 반영 방지 |
| engineer-interfaces | 11/11 | 계약 검사 함수: 단위 변환, 문자열 숫자 거절, 필수 ID 누락 거절, 접수/완료 상태 구분, 멱등 set vs 증가, 요청 ID로 중복 방지, 상관 ID 로그 |
| engineer-test-cases | 9/9 | 수량 규칙 함수에 경계값 테스트 목록 작성, 잘못된 기대값 수정, 실패 재현 조건 기록, 회귀 테스트 추가 |
| engineer-test-integration | 11/11 | 스텁·드라이버 직접 작성, 문장·분기 커버리지를 실행 기록으로 계산, 순환 복잡도(E−N+2) 계산, 병목은 단계별 측정값 비교 |
| engineer-security | 15/15 | 인증/인가 분리 함수, 기본 거절, 최소 권한, `sqlite3` 매개변수 바인딩, `html.escape`, 범위 검사, 오류 메시지에서 비밀 가리기, `hashlib.pbkdf2_hmac`+솔트, 대칭/비대칭은 키 개수 계산 모형, 해시 비교 |
| engineer-build | 11/11 | 산출물 sha256 비교(hashlib), 시맨틱 버전 올리기 함수·튜플 비교(1.10.0 > 1.9.0), 변경 이력 항목 작성, 롤백 대상 목록 |
| engineer-mixed | 5/15 | 위 수업들의 조합 문제(경계 밖 값, 스텁, 정정 요청 거절 검사)를 코드로 |

### 결정이 필요한 점 (봇 확인 요청)

1. **순서**: AICE(7단계) 먼저 → 정처기. 정처기는 14수업을 4묶음 정도로 나눠 게시 제안(계산형 os·network·build → db-storage·sql-change → requirements·interfaces·test-* → design·server·ui·security·mixed).
2. **짝 수업과의 중복**: 정처기 이론 수업 12개는 이미 코딩형 짝 수업(예: engineer-design ↔ engineer-design-code)이 있다. 1:1 전환(180단계 모두 새 코딩 과제)이 원칙이지만 짝 수업과 같은 과제가 될 단계는 짝과 겹치지 않게 다른 조건으로 만든다. 단계 수를 줄여 합치는 것(예: 결합도 6 fill → 2~3 코딩 과제)이 허용되는지 확인 필요.
3. **시험 형식**: 실기 시험은 용어 단답형이 많다. 용어 이름 맞히기(fill 42개)를 동작 구현으로 바꾸면 이름 회상 연습이 사라진다. 이슈 원칙대로 전부 코딩으로 바꾸되, 과제 제목·해설에 정식 용어를 넣는 것으로 충분한지 확인.
4. **SQL 권한 2단계**: Python 모형으로 전환(제안) vs 앱에 PostgreSQL 런타임 추가(앱 변경, 별도 이슈).

## 5. 게시 절차 (각 묶음)

기존 절차(`docs/redesigned-courses.md` 145행 부근, 이슈 댓글): 바뀐 수업만 새 revision + 새 immutable tag → 원격 lesson.json 바이트·sha256 재확인 → 과정 저장소 course.json pin 갱신 + 변경 이력("새 문제는 다시 풀어야 해요"). 기존 수업 ID·이전 tag 보존, 전환 단계는 새 단계 ID. 공개(태그·course.json 커밋) 전에 무엇을 게시할지 봇에게 먼저 보고한다.
