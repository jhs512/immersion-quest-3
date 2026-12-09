# 보안 기초: 해시·비밀번호·HMAC·서명 (JDK만)

Status: created as GitHub issue (see spec.md 4절)
Parent: #10 · 계획: `../spec.md`
Blocked by: 없음

## 범위
- 수업 A 「해시 · 같은 값과 같은 내용은 다르게 확인해요」: `hashCode`·해시 테이블 조회 → 내용 지문(SHA-256)으로 변경 확인·중복 판별 → 「해시가 같으면 내용도 같다」는 반례(작은 해시 충돌) → 변조 감지에 키가 필요함을 겪고 HMAC.
- 수업 B 「비밀번호와 서명 · 되돌릴 수 없게 저장하고 위조를 막아요」: 단순 SHA-256 저장이 같은 비밀번호를 같은 값으로 만드는 문제 → salt·반복(PBKDF2, JDK `SecretKeyFactory`)으로 저장·대조 → 복호화로 대조하지 않음 → 인증 암호화(AES-GCM)로 변조 거절 → 공개키 서명 검증.
- 후보 키: `hash-and-equality`, `password-hashing`, `encryption-and-signatures`.

## 런타임/앱 지원
- 기존 `java`(JDK 25 단일 파일). 새 앱 릴리스 불필요. 암호 알고리즘은 JDK 표준만 사용, 직접 구현하지 않음.

## 선수 관계
- 공개 수업 2 값, 11 메서드, 21 클래스와 객체(equals/hashCode).

## 완료 기준
- `../spec.md` 4절 공통 기준.
- 오답 예: 비밀번호를 고정 salt로 저장, 문자열 `equals`로 MAC 비교(시간 일정 비교 아님), GCM 태그 무시 — 각각 실제 실행으로 거절.
- 결과 문장은 실제 실행 출력(무작위 salt는 출력에서 값이 아니라 「서로 다름/대조 성공」으로 판정).

## 규모
M · 2수업 · 약 14~16단계.
