# 실시간: SSE 재연결 → WebSocket → STOMP

Status: created as GitHub issue (see spec.md 4절)
Parent: #10 · 계획: `../spec.md`
Blocked by: SSE 수업은 없음 · WebSocket/STOMP 수업은 02, 04

## 범위
- 수업 A 「SSE · 서버가 먼저 보내는 한 줄」: 알림 한 줄 수신 → 연결 끊김 뒤 재연결 → `Last-Event-ID`로 빠진 이벤트 재전송(재개 구간의 유실 관찰).
- 수업 B 「WebSocket · 한 연결로 주고받기」: 에코 하나 → 여러 클라이언트에 방송 → 연결 종료 처리.
- 수업 C 「STOMP · 목적지와 구독」: 목적지·구독 추가 → 메시지 권한(07과 연결). STOMP를 별도 전송 기술로 혼동하지 않음.
- **WebRTC 시그널링: 보류**(오너 결정 2026-12-06). 두 피어 브라우저가 필요해 검증 비용이 크다. 이 이슈 범위에 넣지 않는다.

## 런타임/앱 지원
- A: 기존 `java`(JDK `HttpServer`로 SSE 서버, `HttpClient`로 수신) 또는 `web`.
- B·C: JDK에는 WebSocket 서버가 없어 02의 `spring-websocket` 묶음 필요.

## 선수 관계
- 공개 44 HTTP, 42 TCP. B·C는 04, C의 권한 단계는 07.

## 완료 기준
- `../spec.md` 4절 공통 기준. 재연결·유실 판정은 이벤트 ID 순서로(시간 지연 의존 최소화).

## 규모
L · 2~3수업 · 약 14~18단계. SSE는 먼저 단독 게시 가능.
