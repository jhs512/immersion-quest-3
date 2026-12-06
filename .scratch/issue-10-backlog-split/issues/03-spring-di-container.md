# Spring 핵심: 직접 조립에서 DI 컨테이너로

Status: created as GitHub issue (see spec.md 4절)
Parent: #10 · 계획: `../spec.md`
Blocked by: 02

## 범위
- 수업 「DI · 객체를 누가 만들고 어디로 건네나요」: 서비스 생성자에 저장소를 직접 전달 → 구현을 바꿀 때 조립 코드가 흩어지는 문제를 겪음 → 조립을 한 곳(설정 클래스)으로 모음 → `AnnotationConfigApplicationContext`에 같은 조립을 맡기고 결과 비교 → 싱글톤 범위·같은 타입 두 개일 때의 실패와 선택.
- 옛 초안(`ioc-container-principle`, `spring-beans-autowired`) 원본이 없으므로 새로 작성한다(오너 결정 2026-12-06).
- Boot·웹·DB 없음. 애너테이션 목록 암기 금지.

## 런타임/앱 지원
- 02의 `spring-context` 묶음.

## 선수 관계
- 공개 21 클래스와 객체, 22 상속과 컴포지션, 26 객체지향 패턴(Factory).

## 완료 기준
- `../spec.md` 4절 공통 기준.
- 오답 예: 서비스 안에서 `new`로 저장소를 만들어 교체가 반영되지 않음, 후보 빈 두 개를 그대로 둬 기동 실패.

## 규모
M · 1수업 · 약 7~8단계.
