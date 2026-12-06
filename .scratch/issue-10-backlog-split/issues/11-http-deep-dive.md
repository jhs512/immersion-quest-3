# 웹 HTTP 심화: 연결 재사용·캐시 검증·CORS 경계

Status: created as GitHub issue (see spec.md 4절)
Parent: #10 · 계획: `../spec.md`
Blocked by: 없음

## 범위
- 수업 A 「연결 재사용과 캐시 검증 · 다시 받지 않아도 되는 응답」: 요청 여러 번의 TCP 연결 수(keep-alive) → `Connection: close`와 비교 → ETag/If-None-Match로 304 → `Cache-Control`의 의미(공개 38·42와 연결).
- 수업 B 「CORS · 서버는 응답했는데 브라우저가 막아요」: 같은 출처 요청 성공 → 다른 포트 출처에서 실패(서버 로그에는 요청이 도착함) → 응답 헤더 하나로 허용 → 사전 요청(preflight) 조건 → CORS가 서버 보호 장치가 아님을 관찰(07 Security와 역할 분담).

## 런타임/앱 지원
- A: 기존 `java`(JDK `HttpServer`·`HttpClient`, 루프백 자동 포트).
- B: 기존 `web`(Playwright 헤드리스 브라우저) + 로컬 서버 두 출처가 가능한지 착수 시 확인. 불가하면 앱 지원 추가(02와 같은 릴리스 권장).

## 선수 관계
- 공개 44 HTTP, 58 웹 화면(JavaScript fetch).

## 완료 기준
- `../spec.md` 4절 공통 기준. CORS는 실제 브라우저 거절 결과로 판정(헤더 문자열만으로 판정하지 않음).

## 규모
M · 2수업 · 약 12~14단계.
