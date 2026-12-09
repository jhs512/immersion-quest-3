# #10 백로그 분할 계획: DB/Spring 마무리 · Spring Security · 웹·인프라·Node

Status: done (2026-12-06 오너 결정 반영, GitHub 하위 이슈 #21~#34 생성. 2026-12-09 확인: #10과 하위 이슈 #21~#34 모두 닫힘)
작성: 2026-12-06, 기준 origin/main `fe496069`, 공개 과정 `jhs512/mq3-course-redesigned-java-backend` main `1a8059dc`(2026-11-13), 최신 공개 앱 v0.1.0-build.194.
범위: 조사와 계획. 수업·런타임 구현과 게시는 하지 않았다. 2026-12-06 오너 결정에 따라 초안 13개 + 후속 1개를 GitHub 하위 이슈 #21~#34로 만들었고(`Part of #10`), #10은 상위 추적 이슈로 둔다. 초안 원본은 `issues/NN-*.md`.

## 1. 조사한 근거

| 근거 | 확인한 것 |
| --- | --- |
| `gh issue view 10 --comments` | 본문(2026-10-26 기준 체크리스트)과 댓글 3개. 마지막 댓글: Docker 3·DB 8·객체지향 3 = 14수업/75단계를 앱 build.132와 함께 게시, 과정 40수업. Spring·웹/인프라 후속은 미완료라 이슈 유지 |
| 공개 `course.json`(raw, `gh api …/contents/course.json`) | 현재 **61수업**. 분류: java·git·terminal·frontend·db·docker·rust·network·cloud. `scope_note`: 「Spring Boot·JPA·Spring Security는 후속 확장으로 계획」. Spring/JPA/Security/WebSocket/SSE/CORS 수업 0개 |
| `docs/curriculum/principles-expansion.md` | 14수업 현황표, 「기존 초안 22개의 처리」(IoC 2·JPA 7·REST 4는 「앱에 Spring·Gradle 실행 경로가 없어」 범위 밖, 초안 보존), 미구현 DB 후속 주제 |
| `docs/curriculum/java-backend-expansion.md`, `tools/redesigned_courses/java/backend-extension-plan.json` | 묶음 3(DI·Boot)·5(트랜잭션·JPA)·6(해시·보안)·9(실시간)·11(운영)과 후보 수업 키, `lesson_entry_prerequisites` |
| `docs/curriculum/web-server-and-redis-foundations.md` | 웹서버 후보 W1~W10(NGINX, nip.io, 이름 기반 프록시, 진단) |
| `docs/curriculum/docker-cli-introduction.md` | Docker 입문 수업이 「다음 네트워크·Nginx 수업」(nip.io·Host 분기)을 예고함 |
| `src/repository_course.rs`, `src/lesson_runner.rs`, `src/java.rs`, `src/library_sets.rs`, `src/docker_lab.rs` | 실행 방식: Java, JavaProject, Junit, Git, Javascript(Node), Web(Playwright), Python, C, Cpp, Rust, Sql, JavaLibraries, Docker. `java_libraries` 묶음은 `h2`, `postgresql-jdbc` 둘뿐. Java는 소스 실행기(`--source 25`)와 `-Xmx128m`. Docker 이미지 허용 목록은 `busybox·postgres·mysql·nginx`(digest 고정) |
| 원격 브랜치 전수(`git rev-list --count origin/main..origin/<b>`) | 아래 3절 |
| `gh issue list --state all` | #10 하위로 이미 만들어진 이슈 없음. 관련: #12(객관식→코딩 전환, 별도), #11(27~34 삭제, 복구 금지) |

## 2. 공개 / 미공개 구분표

### 2-1. 이미 공개된 것 (중복 제작 금지)

| 영역 | 공개 수업(공개 course.json 번호·제목) | #10 항목과의 관계 |
| --- | --- | --- |
| 객체지향 | 21 클래스와 객체, 22 상속과 컴포지션, 26 객체지향 패턴(Strategy·Factory·Observer) | 14수업 묶음. 완료 |
| DB | 47 SQL 기초, 48 MySQL 제약, 49 JOIN·집계, 50 트랜잭션, 51 H2 수명, 52 JDBC, 53 인덱스, 54 격리·잠금 | 「DB 9」 초안 중 제약·JOIN·인덱스·H2·JDBC(H2)·트랜잭션·동시성은 이것으로 대체 완료 |
| Docker | 36 이미지와 컨테이너(Nginx 직접 실행·볼륨·빌드 캐시), 46 Docker 네트워크(localhost·공개 포트), 55 Compose·DB | 「Docker image layers」의 쓰기 레이어·빌드 캐시, W10 `docker-published-ports`는 사실상 완료 |
| 네트워크 | 37 바이트, 38 주소·포트, 39 IPv4·서브넷·루프백, 40 라우터, 41 DNS, 42 TCP 경계, 43 UDP, 44 HTTP 요청·응답 | 「DNS/IP/loopback/subnet」 완료. HTTP 기초 완료 |
| 클라우드 | 56 VPC·서브넷, 57 서버 수명 | #10 범위 밖(Floci 트랙) |
| 화면 | 58~61 HTML·React·Tailwind·React 원리 | #10 범위 밖 |
| 런타임 | 앱 `java_libraries`(H2, PostgreSQL JDBC), `docker`(소유 Compose 프로젝트, 루프백 자동 포트, 소유 영수증 정리) | Spring 실행 경로는 없음 |

### 2-2. 아직 남은 것 (미공개)

| 영역 | 남은 주제 | 현재 상태 | 하위 이슈 |
| --- | --- | --- | --- |
| 보안 기초 | hashCode·내용 지문·암호학적 해시, 비밀번호 해시, HMAC, 인증 암호화, 서명 | 계획만 | 01 |
| Spring 런타임 | Spring/Boot/JPA/Security 라이브러리 묶음, 컴포넌트 스캔 가능한 실행 방식, 힙·시간 한도, HTTP 검사 | 없음(「Spring·Gradle 실행 경로 없음」) | 02 |
| Spring 핵심 | 수동 조립 → DI 컨테이너(`constructor-di`, 초안 `ioc-container-principle`·`spring-beans-autowired`) | 초안 2개(파일 위치 불명, 6절) | 03 |
| Boot·REST | `spring-boot-first`, `spring-rest-validation`, `http-filter-flow` | 초안 2개 + 계획 | 04 |
| REST 저장·테스트 | `rest-crud-persistence`, `rest-api-test` | 초안 2개 | 05 |
| JPA·트랜잭션 | `jpa-*`(매핑·변경 감지·flush·N+1), `spring-transaction-boundary`, `jpa-optimistic-lock`, `schema-migration` | 초안 7개 + 계획 | 06 |
| Spring Security | 인증 401, 인가 403·소유자 검사, 세션·쿠키, CSRF, CORS 설정 | 시작 안 함 | 07 |
| DB 마무리 | SQL 엔진 차이(MySQL↔PostgreSQL), 생성 키, MySQL Connector/J, 낙관적 버전 열(SQL/JDBC), 직렬화 실패 재시도, MySQL 프로시저·함수·트리거(후순위) | 「최초 후보 중 아직 구현하지 않은 후속 주제」 | 08 |
| 웹서버 | W1~W9: 정적 파일·경로·상태, 포트 가상 호스팅, 리버스 프록시, 포트별 분배, nip.io, 이름 기반 가상 호스팅·프록시, 진단 | 계획만. **공개 수업 36이 예고했지만 미제공** | 09 |
| 인프라 심화 | Nginx 버퍼링·타임아웃·upstream·reload, Docker cgroup 한도(메모리·CPU), 이미지 레이어 공유 | 후보만 | 10 |
| 웹 HTTP 심화 | HTTP 연결 재사용, 캐시 검증(ETag·304), CORS 경계(브라우저 기준) | 후보만 | 11 |
| 실시간 | SSE 재연결·Last-Event-ID, WebSocket 에코, STOMP 목적지·구독·권한, WebRTC 시그널링 | 후보만 | 12 |
| Node·동시 대기 | 이벤트 루프·마이크로태스크, `write()`/`drain` 역압, 제한된 대기(Semaphore·큐 상한) | 후보만. 삭제된 「Node worker」 수업(#11)은 복구하지 않음 | 13 |
| 심화 후보 | Java J1~J14, DB D1~D11(D7·D10·PostGIS 보류) | 목록 원본을 저장소·GitHub에서 찾지 못함 | 오너 결정(6절) |
| 범위 밖 | Redis·Kafka·로컬 AI(확장 계획 7·8·10)는 #10 본문 항목이 아님. PL/pgSQL·RLS·PG 트리거·Supabase 제외 유지 | — | 없음 |

## 3. 이전 작업 브랜치·worktree 점검

- `feat/principles-expansion`(이슈 댓글의 작업 브랜치): main 대비 **앞선 커밋 0** — 전부 반영됨. 이어받을 미공개 작업 없음.
- main보다 앞선 원격 브랜치 15개를 전수 확인했다. Spring·Security·웹서버·Node 관련 미반영 작업은 **없다.**
  - `claude/mq3-final-challenges`(12): AICE·정보처리기사 최종 문제. 무관.
  - `research/network-docker-foundations-20261109`(3): Docker 네트워크 심화 32개 후보 조사 문서 `docs/research/docker-network-foundations-2026-11-09.md`(실행 검증 없음). 하위 이슈 10의 cgroup·레이어와 겹칠 수 있어 **참고·중복 방지 대상**.
  - `research/floci-*`, `feat/floci-cloud-first-lesson-20261109`: 클라우드 트랙. 무관.
  - `codex/native-os-input*`, `fix/mq-macos-report-capture`, `feat/cpp-rust-code-flow`, `feat/js-code-flow`, `feat/course-audit-rust-publish-20261103`: 앱·코드 흐름. 무관.
- 로컬 worktree: main, fix-13, fix-19, plan-12, 이 작업. 관련 미공개 작업 없음.
- 22개 최종 문제 초안: 식별자(`spring-beans-autowired` 등)는 `principles-expansion.md`에만 있고 파일 원본은 이 저장소 전체 이력(`git log --all -S`), 이 PC의 `~/orca/projects`·`~/work`, `gh search code --owner jhs512` 어디에도 없다. Mac 로컬에만 있을 가능성 → 6절 질문 1.

## 4. 하위 이슈 목록

| # (GitHub) | 제목 | 수업 | 새 앱 릴리스 | 선수(하위 이슈) | 규모 |
| --- | --- | --- | --- | --- | --- |
| 01 (#21) | 보안 기초: 해시·비밀번호·HMAC·서명 (JDK만) | 2 | 불필요 | — | M |
| 02 (#22) | Spring 실행 기반: 고정 라이브러리 묶음과 실행 방식 | 0(검사용 탐침) | **필요** | — | L |
| 03 (#23) | Spring 핵심: 직접 조립에서 DI 컨테이너로 | 1 | 02 | 02 | M |
| 04 (#24) | Spring Boot 첫 앱: 응답 하나·검증·오류·필터 | 2 | 02 | 03 | L |
| 05 (#25) | REST 저장과 API 테스트 | 1~2 | 02 | 04 | M |
| 06 (#26) | JPA와 트랜잭션 경계·낙관적 락 | 3 | 02 | 03 | L |
| 07 (#27) | Spring Security: 인증 401·인가 403·소유자·세션·CSRF·CORS | 2~3 | 02 | 01, 04, (05) | L |
| 08 (#28) | DB 마무리: 엔진 차이·생성 키·버전 열·재시도 | 2 | 02(MySQL 묶음만) | — | M |
| 09 (#29) | 웹서버: Nginx 정적 파일에서 이름별 앱 분배까지 (W1~W9) | 3 | 불필요(확인 필요) | — | L |
| 10 (#30) | 인프라 심화: Nginx 운영 설정·컨테이너 자원 한도·이미지 레이어 | 2 | 불필요(확인 필요) | 09 | M |
| 11 (#31) | 웹 HTTP 심화: 연결 재사용·캐시 검증·CORS 경계 | 2 | 불필요 | — | M |
| 12 (#32) | 실시간: SSE 재연결 → WebSocket → STOMP | 2~3 | SSE 불필요, WS/STOMP는 02 | 04(STOMP) | L |
| 13 (#33) | Node 심화: 이벤트 루프·역압·제한된 대기 | 2 | 불필요 | — | M |
| 14 (#34) | 후속: Java 심화(J1~J14)·DB 심화(D1~D11) 후보 재정의(조사만) | 0 | — | — | S |

규모: S ≈ 수업 1개 이하·런타임 변경 없음, M ≈ 수업 1~2개(10~16단계), L ≈ 수업 3개 이상 또는 앱 릴리스 동반. 총 약 22~25수업, 직접 코딩 약 150~190단계 추정(기존 14수업이 75단계인 비율 기준).

모든 하위 이슈의 공통 완료 기준(이슈 #10 댓글의 조건을 그대로 따른다):
1. 실제 엔진·런타임에서 준비 코드 실패 · 정답 통과 · 오개념 오답 거절 · 동등한 대안 답 통과 · 변형 입력 확인(기록: `tests/lesson-cases/*.json`, `*.replay.json`).
2. `python tools/narrate.py`로 바뀐 미션 해설 재생성, 해설 출력 재생 검증, `python tools/build-kpc-course.py` 통과.
3. 앱 호환성·회귀 검사(Windows·Mac·실제 엔진 CI), 새 실행 방식이 있으면 **앱 릴리스 먼저**.
4. 새 immutable revision 게시 → 공개 course.json 재조회로 SHA256·revision 대조 → 실제 앱에서 플레이 확인.
5. 공개 `scope_note`·수업 예고 문구를 실제 제공 범위에 맞게 갱신.
6. AGENTS.md 레벨링 원칙 1~11 준수(특히 「쓸모를 겪은 뒤 도입」, 「1~3줄 수정」, 「필요한 결합만」).

## 5. 추천 착수 순서와 이유

두 갈래를 병렬로 진행한다. 앱 릴리스가 필요한 갈래(Spring)는 리드 타임이 길어 먼저 시작하고, 그동안 새 런타임이 필요 없는 수업을 낸다.

1. **09 웹서버(Nginx·nip.io)** — 이미 공개된 수업 36의 예고(「다음 수업에서 nip.io·Nginx로 요청을 나눔」)가 지켜지지 않은 상태다. 런타임 허용 목록에 `nginx`가 이미 있어 앱 릴리스 없이 갈 가능성이 높고, 선수 수업(41 DNS, 44 HTTP, 36·46 Docker)이 모두 공개돼 있다.
2. **02 Spring 실행 기반** — Spring/JPA/Security 7개 하위 이슈(03~07, 08 일부, 12 일부)의 공통 관문. 앱 릴리스→게시 순서라 가장 오래 걸린다. 01·09와 동시에 착수한다. MySQL Connector/J 묶음(08)과 WebSocket 묶음(12)을 같은 릴리스에 넣어 릴리스 횟수를 줄인다.
3. **01 보안 기초(JDK만)** — 07 Security의 선수이고 런타임이 필요 없다. 「비밀번호는 복호화로 대조하지 않는다」 같은 원리를 Spring 설정 없이 먼저 겪게 한다(원칙 9).
4. **03 → 04 → 06 → 05 → 07** — 02 릴리스 뒤. DI(03)는 Boot 없이 `spring-context`만으로 가능해 가장 작다. 04에서 웹·필터를 들인 뒤, 06 JPA는 웹 없이 H2+JPA로 독립 진행 가능(03만 선수). 05는 04·저장(JDBC 52)을 잇는 결합 수업. 07은 01·04가 필요하고 소유자 검사는 05의 저장이 있으면 자연스럽다.
5. **08 DB 마무리** — 02의 MySQL 묶음이 나오면 언제든. 공개 DB 8수업 바로 뒤를 채우는 작은 작업.
6. **11, 13, 12(SSE)** — 런타임 추가 없이 언제든 가능한 독립 수업. 여유 인력이 있으면 09와 병렬로 낸다. 12의 WebSocket·STOMP는 02·04 뒤.
7. **10 인프라 심화** — 09 뒤. `research/network-docker-foundations-20261109`의 32개 후보와 겹치는 부분을 먼저 정리해 중복을 막는다.

## 6. 오너 결정 (2026-12-06 확정)

| 질문 | 결정 | 반영 |
| --- | --- | --- |
| 1. 22개 초안 원본 | 원본 없음 → 새로 작성 | 03·04·05·06·08(#23~#26, #28) 범위에 명시 |
| 2. Spring 실행 방식 | `java_libraries` 묶음(Maven Central sha256 고정) | 02(#22) |
| 3. Boot 버전 | 02 스파이크에서 공식 문서(JDK 25 지원·GA)로 확인해 고정 | 02(#22) |
| 4. 사람 검토 | 사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고 | 모든 하위 이슈의 공통 완료 기준 6 |
| 5. J1~J14 / D1~D11 | #10에서 빼고 후속 이슈 1개로 | 14(#34) |
| 6. WebRTC | 보류 | 12(#32) 범위에서 제외 표시 |
| 7. #10 처리 | 상위 추적 이슈로 유지, 하위 이슈 체크리스트를 댓글로 | [#10 댓글](https://github.com/jhs512/immersion-quest-3/issues/10#issuecomment-7453572208) |

추천 순서는 5절 그대로 진행한다. 병렬 착수 3개: #29(Nginx·nip.io), #22(Spring 런타임), #21(JDK 보안 기초).
