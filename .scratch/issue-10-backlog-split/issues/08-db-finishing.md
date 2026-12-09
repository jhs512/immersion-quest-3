# DB 마무리: 엔진 차이·생성 키·버전 열·재시도

Status: created as GitHub issue (see spec.md 4절)
Parent: #10 · 계획: `../spec.md`
Blocked by: 02(MySQL Connector/J 묶음만)

## 범위
- 수업 A 「같은 SQL, 다른 엔진 · MySQL과 PostgreSQL이 다르게 답해요」: 공통 SQL 반복 없이 차이만(문자열 비교·대소문자, 자동 증가와 생성 키, 오류/경고 처리, 격리 기본값). JDBC `getGeneratedKeys`로 생성 키 받기(MySQL Connector/J 첫 사용).
- 수업 B 「버전 열과 재시도 · 덮어쓰기를 들키게 해요」: SQL/JDBC만으로 버전 열 조건부 UPDATE와 영향 행 수 → PostgreSQL 직렬화 실패(40001) 재시도. 06 JPA `@Version`의 선행 원리.
- 후순위 후보: MySQL 프로시저·함수·트리거(별도 결정). PL/pgSQL·RLS·PG 트리거·Supabase 제외 유지.
- 옛 초안(`mysql-differences`, `jdbc-simpledb`) 원본이 없으므로 새로 작성한다(오너 결정 2026-12-06).

## 런타임/앱 지원
- `docker`(mysql·postgres 이미지 기존 허용), `java_libraries`에 `mysql-connector-j` 추가(02 릴리스에 포함).

## 선수 관계
- 공개 47~54 DB 수업, 55 Compose·DB.

## 완료 기준
- `../spec.md` 4절 공통 기준. 실제 MySQL 8.4·PostgreSQL 18에서 엔진별 결과를 다른 엔진 결과로 표시하지 않음.

## 규모
M · 2수업 · 약 10~12단계.
