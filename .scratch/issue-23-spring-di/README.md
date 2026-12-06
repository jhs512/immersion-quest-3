# 이슈 #23 Spring 핵심 수업(직접 조립 → DI 컨테이너) — 검증 근거

상위: #10 분할 계획(PR #20의 `.scratch/issue-10-backlog-split/`). 2026-12-06 오너 위임 결정으로 사람 검토 없이 진행했다. 옛 초안(`ioc-container-principle`, `spring-beans-autowired`)은 원본이 없어 새로 작성했다.

## 수업

| 키 | 제목 | 스텝 | 런타임 |
| --- | --- | --- | --- |
| `spring-di` | DI · 객체를 누가 만들고 어디로 건네나요 | 7 (마지막은 도전) | 1~3 `java`(JDK 25 단일 파일), 4~7 `java_libraries` + `spring-context`(컴파일 실행) |

- 원본 모듈: `tools/principles_lessons/p1_spring_di.py`. `make.py`의 `MODULES`·`LATER_ORDER`에 더했다(principles-runtime CI가 실제 엔진으로 검증).
- 흐름: 서비스 안의 new → 생성자로 건네기(1) → new가 두 곳이면 저장소가 갈라짐(2) → 설정 클래스로 모으되 메서드가 부를 때마다 new 하는 함정(3) → 같은 설정을 `AnnotationConfigApplicationContext`에 맡기고 「저장소를 만들어요」가 3번→1번으로 줄어드는 것 비교(4) → 기본 싱글톤 때문에 초안이 섞이고 `@Scope("prototype")`으로 가름(5) → 같은 타입 빈 둘이면 `NoUniqueBeanDefinitionException`으로 기동 실패, `@Primary`로 선택(6) → 도전: 받은 저장소를 버리는 서비스 + 정하지 않은 후보(7).
- 컨테이너가 필요해지기 전(1~3)에는 Spring을 올리지 않는다(원칙 5·9). Boot·웹·DB·컴포넌트 스캔·애너테이션 목록 암기는 없다.
- 학생 수정은 스텝마다 1~3줄(PRD 검증기가 강제). 코드 흐름 보기는 쓰지 않는다(`java_libraries`는 추적 불가, 원칙 10).
- 선수: `java-class-objects`, `java-inheritance-composition`, `java-oop-patterns`(Factory). 카탈로그에서 `password-and-signatures` 뒤(38번째)에 둔다. 새 분류 `spring`(제목 「Spring」). 기존 수업의 상대 순서는 바뀌지 않는다.

## 실제 채점기 검증 (`cargo run --example validate_redesigned_lesson`)

| 키 | lesson sha256 | 스텝 | 거절 오답 | 통과 대안 정답 | 시간 |
| --- | --- | --- | --- | --- | --- |
| spring-di | `a26d394f9bb3…` | 7 | 10 | 7 | 99s |

결과 파일: `evidence/spring-di.validate.json`(`passed: true`). 시작 코드는 모든 스텝에서 실패하고 정답은 통과한다. 해설의 run 출력은 기록된 실제 출력과 일치한다(스텝 6·7의 첫 실행은 `expect_error: NoUniqueBeanDefinitionException`으로 stderr를 확인).

이슈에 적힌 오개념 오답은 실제 실행에서 거절된다.

- 서비스 안에서 new로 저장소를 만들어 교체가 반영되지 않음: 스텝 1(`this.store = new UniqueMemoStore()` → list 입력에서 중복이 빠짐), 스텝 7(같은 실수 → 통계 0개).
- 후보 빈 두 개를 그대로 둬 기동 실패: 스텝 7(`@Primary` 제거 → `NoUniqueBeanDefinitionException`), 스텝 6(두 빈 모두 `@Primary` → 「more than one 'primary' bean」).

그 밖의 거절: 통계 줄에만 new가 남음(2), 설정 메서드에 new 재등장(3), 통계만 직접 조립(4), 저장소에 prototype(5), `@Scope("singleton")`(5), 모두 담는 저장소를 기본으로(6).
대안 정답: `Objects.requireNonNull`(1), `var`(2), 지연 초기화(3), 이름+타입 `getBean`(4), `SCOPE_PROTOTYPE` 상수(5), 받는 두 곳의 `@Qualifier("uniqueMemoStore")`(6·7).

## 해설 재생 (`tools/principles_lessons/record.py`)

`replay_lesson_outputs`로 재생했다(`evidence/spring-di.replay.json`): 7 스텝, 17 답안, 문제 없음. 기록은 `tools/principles_lessons/recorded/spring-di.json`이다. 해설의 결과 문장(「저장소를 만들어요가 세 번」, 「지아의 초안이 장보기, 운동」, 「통계 0개」 등)은 녹화된 실제 출력과 한 줄씩 대조했다.

말하는 문장은 45자 이내로 맞췄다. 「조심하세요」 7개는 스텝마다 다르고, 각각 기록된 오답과 연결해 `narration-review.json`에 작성자 문맥 검토로 남겼다(사람 검토 아님).

## 회귀 검사 (로컬, Windows 11 · Temurin 25.0.3)

- `cargo test --test lesson_registry --test backend_journeys --test bundled_courses --test content_updates --test code_flow_policy`, `--lib course_authoring_tests`, `--lib library_sets`: 모두 통과. 개수(자바 과정 64→65, 등록 수업 118→119, 스텝 1164→1171)를 갱신했다.
- `tools/test_*.py`: 이 브랜치 17건 실패, 같은 시점 `origin/main` 18건 실패. 이 브랜치에만 있는 실패는 없다. 남은 실패는 기존 것이다(Docker 데몬 없음, `aice` 분류 등). 줄어든 1건은 `test_narration_openings`의 낡은 총계(main 1145, 실제 1164)를 1171로 맞춘 것이다.
- Windows·Mac·실제 엔진 CI 결과는 아래 「CI」 절.

## 알려진 한계

- 채점은 출력만 본다. 스텝 6에서 `@Primary` 대신 매개변수 이름을 `uniqueMemoStore`로 바꾸는 답(이름 대체 매칭)도 통과한다. 동등한 선택이라 막지 않았다.
- 스텝 4의 「저장소를 만들어요」 1번은 싱글톤 빈이 미리 만들어지는(eager) 기본 동작에 기대고 있다. spring-context 7.1.0에서 확인했다.

## 게시 (2026-12-06, 오너 위임 승인)

- 게시 직전 라이브 `jhs512/mq3-course-redesigned-java-backend` course.json: 커밋 `81431c6f`(같은 시각 #31 HTTP 수업이 먼저 게시됨), 67수업, 파일 sha256 `4ad18866…`.
- 첫 게시 시도에서 도구가 멈췄다. #31이 scope_note에 자기 문구를 더해 #21 문장과 달라졌기 때문이다. 도구는 #21 문장과 #31 문장을 모두 알아보고, 각각에 Spring DI 문구만 더하게 고쳤다. 다른 문장이면 여전히 멈춘다.
- 드라이런 차이: 수업 하나 추가(`password-and-signatures` 뒤 38번째), `spring` 분류 하나, 새 수업 예고 하나, 변경 이력 한 줄, scope_note에 「스프링 컨테이너로 객체를 조립하는 Spring DI 기초」 추가. 도구의 `scoped_difference`가 기존 참조·순서·예고·분류·변경 이력이 그대로인지 확인한다.
- `require_publishable`: 최신 공개 릴리스 v0.1.0-build.203이 `spring-context`를 고정해 통과했다. 공용 `publish_file`에서 한 번 더 확인한다.
- `python tools/publish-spring-di-lesson.py --publish` 결과: 라이브 커밋 `4f685c19`, 68수업, course.json sha256 `f8ed1a97d7049e4e…`.
- 공개 course.json을 다시 받아 대조했다. 수업 참조의 sha256·revision이 로컬과 같고, 공개 `spring-di-1` 태그(커밋 `d6eb0aab`)의 lesson.json 바이트가 로컬 `courses/redesigned/spring-di.json`(sha256 `a26d394f…`)과 같다. 기존 67수업의 참조·순서·예고·분류·변경 이력은 같고, 기존 67개 태그가 가리키는 커밋도 게시 전후가 같다.
- 공개 앱 v0.1.0-build.203(설치 파일 sha256 `e1ca6ba2…`, SHA256SUMS와 일치)에서 확인했다. 설치된 실행 파일은 spring-context 묶음을 고정하고 있고, 빌드 시각 14:40이 build.203 릴리스 실행 시간(14:22~14:48Z) 안에 든다. 수업 목록의 Spring 분류에 「수업 38 · DI · 객체를 누가 만들고 어디로 건네나요」가 선택 · spring-di-1 · 필수 문제 0/7과 세 선수 학습과 함께 보인다. 수업을 링크(`molipquest://open?course=…&lesson=lsn_ec43ed10-…`)로 열면 수업 예고가 보인다. 문제 4(spring-context)의 시작 코드를 「코드 실행」하면 1.52초 만에 기록된 출력(`저장소를 만들어요` 세 번)이 나온다. 코드 흐름 보기는 「프로젝트와 라이브러리 실행의 코드 흐름 보기는 아직 지원하지 않아요」로 막혀 있다.
- 해설 재생의 음성과 강조 동기는 앱에서 들어 보지 않았다.

## CI (`jhs512/lesson-23-spring-di`, 커밋 94132dd9)

- Principles runtime validation 47665787103: 성공. ubuntu-24.04 실제 엔진에서 `PASS spring-di`.
- Library sets runtime validation 47665793151: 성공. windows-latest·macos-15·ubuntu-24.04에서 spring-context DI 탐침 포함.
- Player pilot validation 47665790271(core, `spring-*`): 세 플랫폼 실패. 실패 지점은 macos-15 `engineer_c_arrays` 오답 가드, windows·macos-intel 네이티브 WebView 구동 종료다. #21 PR(47633978860)과 main(47629557598)에서도 실패한 단계이고, 이 수업과 관계없다. 앞 단계가 실패해 `spring-*` 수업 사례 단계는 실행되지 않았다. macOS에서 이 수업 자체의 채점은 CI로 확인하지 못했다(macOS의 spring-context 실행은 탐침으로 확인).
