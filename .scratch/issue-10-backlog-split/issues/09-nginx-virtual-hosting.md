# 웹서버: Nginx 정적 파일에서 이름별 앱 분배까지 (W1~W9)

Status: created as GitHub issue (see spec.md 4절)
Parent: #10 · 계획: `../spec.md`, 상세 후보 `docs/curriculum/web-server-and-redis-foundations.md` 3절
Blocked by: 없음

## 범위
- 수업 A 「웹서버 · 파일 하나가 응답이 되기까지」(W1·W2·W3): 정적 파일 응답 → 경로별 200/404 → 수신 포트로 사이트 두 개.
- 수업 B 「리버스 프록시 · 앞 서버가 뒤 앱에 다시 요청해요」(W4·W5): 직접 요청 vs 프록시 경유(양쪽 로그) → 앞 포트별로 앱1·앱2 분배.
- 수업 C 「이름으로 나누기 · 같은 IP·같은 포트에서 다른 앱」(W6·W7·W8·W9): nip.io 이름 두 개가 같은 루프백 IP → 아직 같은 응답 → `server_name`으로 분기·기본 서버 → 앱 두 개로 프록시 → 이름 오타·포트 오타·없는 파일·중단된 앱을 하나씩 넣고 해석 실패/연결 실패/404/502 구별.
- W10(공개 포트)은 공개 46으로 완료 — 제외.
- 공개 수업 36의 예고 문구(「nip.io·Nginx로 요청을 나눔」)를 이 수업으로 충족하고 예고를 갱신.

## 런타임/앱 지원
- 기존 `docker` 실행 방식(이미지 허용 목록에 `nginx` 있음, digest 고정). 앱1·앱2는 busybox httpd 또는 작은 Java 서버 컨테이너 — 허용 목록 추가가 필요하면 앱 릴리스 필요(착수 시 먼저 확인).
- nip.io는 인터넷 DNS 의존과 DNS 재바인딩 보호가 있으므로 채점은 `curl --resolve`/Host 헤더로 하고, 실제 nip.io 해석은 관찰용 선택 단계로 분리(`docs/curriculum/docker-cli-introduction.md` 61~70행 메모 준수).
- `nginx -t`·reload, 학습자 설정 파일 검사(고정 호스트 포트·0.0.0.0 공개 거절)는 기존 Compose 검사 규칙 재사용.

## 선수 관계
- 공개 36 Docker, 41 DNS, 44 HTTP, 46 Docker 네트워크.

## 완료 기준
- `../spec.md` 4절 공통 기준. Windows·Mac 실제 Docker에서 소유 자원만 정리, 3306/8080 등 고정 포트 미사용.

## 규모
L · 3수업 · 약 20~24단계.
