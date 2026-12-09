# 인프라 심화: Nginx 운영 설정·컨테이너 자원 한도·이미지 레이어

Status: created as GitHub issue (see spec.md 4절)
Parent: #10 · 계획: `../spec.md`
Blocked by: 09

## 범위
- 수업 A 「Nginx 운영 설정 · 느린 앱 앞에서 무엇이 기다리나요」: upstream 두 개와 한쪽 중단 → `proxy_read_timeout`으로 504 → 버퍼링 켜고 끄기로 응답 도착 시점 비교 → 설정 오류를 `nginx -t`로 막고 reload가 연결을 끊지 않음을 확인.
- 수업 B 「컨테이너 자원 · 한도를 넘으면 무슨 일이」: 메모리 한도 초과로 OOMKilled(종료 코드 137) → CPU 한도로 처리 시간 비교 → 이미지 레이어 공유(`docker history`, 같은 베이스 재사용). 공개 36의 쓰기 레이어·빌드 캐시와 중복되지 않게.
- `research/network-docker-foundations-20261109`의 32개 후보(Floci·네트워크 트랙)와 겹치는 항목을 착수 전에 정리.

## 런타임/앱 지원
- 기존 `docker`. 자원 한도 플래그·`docker history` 허용 여부를 `src/docker_lab.rs` 검사 규칙에서 확인(필요 시 앱 릴리스).
- Docker Desktop(Windows/Mac VM)에서 cgroup 관찰 값이 Linux와 다를 수 있어 판정은 종료 코드·상태로.

## 선수 관계
- 09, 공개 36·55.

## 완료 기준
- `../spec.md` 4절 공통 기준. 시간 기반 판정은 넉넉한 경계와 반복 실행 기록으로 비결정성 배제.

## 규모
M · 2수업 · 약 12~14단계.
