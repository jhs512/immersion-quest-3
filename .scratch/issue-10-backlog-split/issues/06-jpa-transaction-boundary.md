# JPA와 트랜잭션 경계·낙관적 락

Status: created as GitHub issue (see spec.md 4절)
Parent: #10 · 계획: `../spec.md`
Blocked by: 02, 03

## 범위
- 수업 A 「JPA · 객체를 바꿨는데 UPDATE가 나가요」: 매핑 하나 → 저장·조회 → 변경 감지 → flush 시점을 실행 SQL로 관찰.
- 수업 B 「조회 횟수 · 관계를 늘리면 쿼리가 몇 번 나가나요」: 데이터·관계를 조금 늘려 N+1 관찰 → 페치 조인/배치로 쿼리 수 비교.
- 수업 C 「@Transactional · 언제 되돌리고 언제 안 되돌리나요」: 정상 롤백 → 같은 클래스 안 호출(프록시 경계) 반례 → 체크 예외 롤백 규칙 반례 → `@Version` 낙관적 락과 충돌 처리.
- 후보 키: `jpa-entity-lifecycle`, `jpa-query-cost`, `spring-transaction-boundary`, `jpa-optimistic-lock`, `schema-migration`(마이그레이션은 필요성이 확인되면 08 또는 별도).
- 웹 없음. 「@Transactional이 모든 실패를 되돌린다」고 가르치지 않음.

- 옛 초안 원본이 없으므로 새로 작성한다(오너 결정 2026-12-06).

## 런타임/앱 지원
- 02의 `spring-boot-jpa`(H2). 실행 SQL 로그를 출력으로 판정.

## 선수 관계
- 03. 공개 50 트랜잭션, 52 JDBC, 54 격리·잠금.

## 완료 기준
- `../spec.md` 4절 공통 기준. 쿼리 수·남은 행·버전 값으로 판정(로그 문구 일치에만 의존하지 않음).

## 규모
L · 3수업 · 약 18~22단계.
