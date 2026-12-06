# 이슈 #12 종료 근거

확인 일시는 2026-12-06이에요. 이 작업에서 이슈는 닫지 않았고, PR #41도 그대로 열어 두었어요(draft).

## 1. 변경 이력 정정 게시

정처기 4묶음 변경 이력 요약의 문제 수를 75개에서 80개로 고쳤어요(28+23+9+15+5=80). 정정에는 `tools/publish-history-correction.py`를 썼어요.

**드라이런**
- 원격 파일을 다시 직렬화한 결과가 원격 원본과 바이트 단위로 같은지 먼저 확인했어요.
- 원본과 정정본의 차이는 아래 한 줄뿐이에요.
  ```
  -      "summary": "…판단·용어 문제 75개를 코드를 고쳐 실행하는 문제로 바꿨어요.",
  +      "summary": "…판단·용어 문제 80개를 코드를 고쳐 실행하는 문제로 바꿨어요.",
  ```
- 바이트 수는 정정 전후 모두 82439예요.

**게시 결과**

| | 커밋 | course.json sha256 | 바이트 |
|---|---|---|---|
| 정정 전 | ffe236f108f4cddee47e11bd112a697fae78eb59 | f93243a531025beb1afe44bec8b04b8f5b9b7ce4b93c12400da708c6bf0e5a27 | 82439 |
| 정정 후 | b04896ddaca9b61bacafe89010658ee29605d281 | 52fa64c2e96f45fc2a08d61c7381d1265b5f3c1e52020a7e24d611025e6fee6b | 82439 |

- 게시는 blob sha 비교 후 교체(compare-and-swap) 방식이라, 그 사이 원격이 바뀌었으면 쓰지 않아요.
- 게시 뒤 새 커밋과 main의 course.json을 다시 읽어 게시한 바이트와 같은지 확인했어요.
- `final_evidence.py`로 부모 커밋과 main을 따로 비교해, 바뀐 것이 75→80 한 줄뿐임을 다시 확인했어요.
- 브랜치의 `tools/publish-coding-issue12.py` 요약 원문도 80개로 맞췄어요.

## 2. 공개 과정 전체 (course.json@main)

`.scratch/coding-conversion-aice-engineer/final_evidence.py`로 확인했어요. 이 스크립트는 세 과정마다 main의 course.json을 읽고, pin된 모든 수업의 태그에서 lesson.json을 받아 확인해요.
- 받은 lesson.json의 sha256이 pin과 같은지
- 단계 수와 interaction이 남은 단계 수

| 과정 | main 커밋 | course.json sha256 | pin된 수업 | 태그 바이트 = pin | 총 단계 | interaction |
|---|---|---|---|---|---|---|
| 자바 백엔드 (java-backend) | b4c6a60138eda514328dda9718a61b41c5c6be2b | c31725c0ef4339e12c850ff629e43cfdf7886fe317e996a4925f6e98f6676ffc | 66 | 전부 일치 | 588 | **0** |
| AICE Associate (aice-associate) | dc43efde86318cd1cba72a152c35f9af018ccb96 | 70019b6edf1bfbe81a4317e0e0beef1a8969941c084fe62c0d90ebb2b3bc2b77 | 24 | 전부 일치 | 228 | **0** |
| 정보처리기사 실기 (engineer-practical) | b04896ddaca9b61bacafe89010658ee29605d281 | 52fa64c2e96f45fc2a08d61c7381d1265b5f3c1e52020a7e24d611025e6fee6b | 62 | 전부 일치 | 694 | **0** |

세 과정을 합치면 152수업, 1510단계이고 interaction은 0이에요. 스크립트 결과는 `RESULT OK`예요.

## 3. 공개 앱 build.197에서 바뀐 수업 열기

- **앱 버전**: 설치된 공개 앱의 앱 설정에 「최신 버전입니다 · 빌드 197」이라고 나와요. 릴리스 v0.1.0-build.197의 대상 커밋은 fd8107fb예요.
- **과정 화면**: 정처기 과정은 「최신 내용이에요」 상태이고, 수업 목록에 4묶음 버전이 모두 보여요.
  - engineer-design-7
  - engineer-server-7
  - engineer-ui-5
  - engineer-security-7
  - engineer-mixed-8
- **수업 열기**: 「보안 · 같은 재고 서비스의 경계를 지켜요」(engineer-security-7)를 열었어요.
  - 15문제의 새 제목이 모두 나와요.
  - 마지막 도전은 「주문 조회 경계에서 보안 검사를 구별하세요」예요.
  - 문제 1에서 편집기에 시작 코드가 나와요.
  - 코드를 실행하니 0.14초 만에 「비밀번호 확인: True / 관리 기능: 허용」이 나왔어요. 변환 명세의 시작 코드 출력과 같아요.
  - 화면: `build197-engineer-security.png`
- **확인 방법**: 이 PC에서는 화면 캡처가 막혀 있었어요. 그래서 앱을 WebView2 원격 디버깅 포트와 함께 띄우고 DOM을 읽고 눌렀어요. 앱 바이너리는 바꾸지 않았고, 확인이 끝난 뒤 앱을 종료했어요.

## 4. 남은 것

- 이슈 #12 종료 여부를 결정해 주세요. 이 작업에서는 닫지 않았어요.
- PR #41의 draft 해제와 머지 여부를 결정해 주세요. 상태는 `engineer-batches-2-4-and-pr41.md`에 정리했어요.
