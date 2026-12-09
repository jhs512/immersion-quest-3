# Spring 실행 기반: 고정 라이브러리 묶음과 실행 방식

Status: created as GitHub issue (see spec.md 4절)
Parent: #10 · 계획: `../spec.md`
Blocked by: 없음 (오너 결정 2026-12-06: `java_libraries` 묶음 방식 확정. Boot 버전은 이 스파이크에서 공식 문서로 JDK 25 지원 GA 버전을 확인해 고정)

## 범위 (앱 작업, 수업 없음)
- `src/library_sets.rs`에 Maven Central 경로 + sha256 고정 묶음 추가(전이 의존성까지 전부 명시, 수업은 묶음 이름만 고름):
  - `spring-context`(DI만, 웹 없음) — 03
  - `spring-boot-web`(Boot·내장 서버·JSON·검증) — 04, 05
  - `spring-boot-jpa`(Data JPA·Hibernate·H2) — 06
  - `spring-boot-security`(Security 추가) — 07
  - `spring-websocket`(WebSocket·STOMP) — 12
  - `mysql-connector-j` — 08
- Spring Boot 버전 고정: 공식 문서(지원 JDK 범위·GA 여부)로 확인한 근거를 이슈에 남기고 고정.
- 실행 방식 구현. 현재 `java_libraries`는 소스 실행기(`java --source 25`)라 컴파일된 `.class` 리소스가 없어 Spring 컴포넌트 스캔이 동작하지 않을 가능성이 높다 → 스파이크로 확인하고, 필요하면 `javac`로 실행 폴더에 컴파일 후 실행하는 경로를 추가.
- 힙 한도(현재 `-Xmx128m`)·시간 제한을 Boot 기동에 맞게 측정 후 조정. 서버 포트는 `0`(루프백 자동 배정)만 허용하고 실제 포트를 읽어 같은 JVM의 검사 코드가 `HttpClient`로 요청.
- 첫 다운로드 크기·캐시 위치(`course-tools`)·오프라인 재실행 확인. 정리: 실행마다 새 폴더, 고정 포트(8080 등) 미사용.
- 옛 앱이 새 묶음 이름을 만나면 이전 과정을 유지하는지 확인(가짜 수업 표시 금지).
- 게시 도구가 「이 묶음을 지원하는 공개 앱 버전」을 확인하도록 갱신.

## 런타임/앱 지원
- 이 이슈 자체가 앱 릴리스. Windows x64·Mac ARM64·실제 엔진 CI 전부 통과 후 설치 파일 공개.

## 선수 관계
- 없음. 03, 04, 05, 06, 07, 08(MySQL 묶음), 12(WebSocket/STOMP)의 선행 조건.

## 완료 기준
- 묶음별 탐침 수업(테스트 전용)이 Windows·Mac에서 정답 통과·오답 거절, 기동 시간·메모리 측정값 기록.
- sha256 불일치 시 실행 거부 단위 시험.
- 앱 릴리스 공개와 체크섬 대조, 릴리스 노트에 지원 묶음 명시.

## 규모
L · 앱 릴리스 1회(가능하면 08·12 묶음 포함).
