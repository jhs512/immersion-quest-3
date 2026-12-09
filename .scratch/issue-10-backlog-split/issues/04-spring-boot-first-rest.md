# Spring Boot 첫 앱: 응답 하나·검증·오류·필터

Status: created as GitHub issue (see spec.md 4절)
Parent: #10 · 계획: `../spec.md`
Blocked by: 02, 03

## 범위
- 수업 A 「Spring Boot · 요청 하나에 응답 하나」: 공개 44에서 손으로 읽던 HTTP를 Boot 컨트롤러로 → 경로 변수·없는 번호 404 → JSON 응답 필드 하나.
- 수업 B 「입력 검증과 오류 응답 · 잘못된 요청을 일관되게 거절해요」: DTO 하나 → 검증 실패를 500이 아닌 400으로 → 오류 본문 형식 통일 → 요청 흐름을 보는 필터 하나(07 Security 필터 체인의 예고).
- 후보 키: `spring-boot-first`, `spring-rest-validation`, `http-filter-flow`. DB 없음.

- 옛 초안 원본이 없으므로 새로 작성한다(오너 결정 2026-12-06).

## 런타임/앱 지원
- 02의 `spring-boot-web`. 포트 0, 같은 JVM 검사 코드가 HTTP 요청.

## 선수 관계
- 03. 공개 44 HTTP 요청과 응답, 38 주소와 포트.

## 완료 기준
- `../spec.md` 4절 공통 기준.
- 상태 코드·헤더·본문을 실제 HTTP 응답으로 판정. 고정 포트 사용 답은 거절.

## 규모
L · 2수업 · 약 14~16단계.
