# 정보처리기사 2~4묶음 게시 결과와 PR #41 머지 준비 상태

작성 2026-12-06. 이슈 #12, 작업 task_071faf2ab860.

## 결과 요약

정보처리기사 공개 과정(engineer-practical)의 interaction 스텝이 0이 됐어요. 게시 뒤 확인 스크립트가 원격 과정 전체 62수업·694스텝을 다시 셌어요.

| 묶음 | 수업(바꾼 스텝) | 과정 커밋 | course.json sha256 | 남은 interaction |
|---|---|---|---|---|
| 1 | os·network·build | 72f034a2 | (1묶음 보고) | 141 |
| 2 | db-storage 19·sql-change 11 | d962302e | 5d037c09… | 120 |
| 3 | requirements 9·interfaces 11·test-cases 9·test-integration 11 | 955e1926 | 3578277c… | 80 |
| 4 | design 28·server 23·ui 9·security 15·mixed 5 | ffe236f1 | f93243a5… | **0** |

4묶음 태그와 sha256:

| 태그 | sha256 |
|---|---|
| engineer-design-7 | e74a20398fd81d7da0450fe90cb25e2d39aa5a9f7ad3d7ae88e53a0ebed5e1c1 |
| engineer-server-7 | 123a8324debe029a6c8db8ce62e47d6961f8c6a7505d0e8eba2444c05409e826 |
| engineer-ui-5 | 7d1070cccb7c6eed82f747ab88103815d6dd59592e6a463e7e1ae46b4852befc |
| engineer-security-7 | f41e3d3c81eadc44f32213c1f92bb0a644aaa0ddbf2cf7631fa2dd9e78dfa21e |
| engineer-mixed-8 | 45d754cd74da5a20c3db90d4b7a27baa03bf7aebf45d5443eda74847b77a484c |

과정 course.json 전체 sha256(4묶음 뒤): f93243a531025beb1afe44bec8b04b8f5b9b7ce4b93c12400da708c6bf0e5a27.

## 4묶음 게시 기준 확인

- **변환 검증**: 수업마다 `coding_conversion.py all`이 끝까지 통과했어요. 이 과정이 각 새 스텝마다 아래를 실제 실행으로 확인해요.
  - 시작 코드는 실패해요.
  - 정답은 통과해요.
  - 흔한 오답은 거절돼요.
  - 대안 정답은 통과해요.

  | 수업 | 검증 스텝 | 거절한 오답 | 통과한 대안 |
  |---|---|---|---|
  | design | 28 | 29 | 28 |
  | server | 23 | 30 | 23 |
  | ui | 9 | 12 | 9 |
  | security | 15 | 19 | 15 |
  | mixed | 15 (새 5 포함) | 25 | 15 |

- **validator**: `build-kpc-course.py --check`가 통과했어요(7챕터·20단원·203미션·108코딩·213퀴즈). 아래 Rust 테스트도 모두 통과했어요.
  - `bundled_courses`
  - `change_history`
  - `challenges`
  - `certification_*`
- **드라이런 차이**: 바뀐 것은 대상 5행의 revision·sha256뿐이에요.
  - 도전 스텝 ID 4개가 바뀌었어요.
    - design stp_154f7326→stp_b6f53d12
    - server stp_01911fdc→stp_c1e41c9a
    - ui stp_1dae794b→stp_6c9f189c
    - security stp_f46227a0→stp_40535924
  - mixed의 도전은 이미 코드 문제라 그대로예요.
  - 변경 이력에 1건이 더해졌어요.
  - 나머지 57행은 바이트 단위로 같아요. REMOTE_ONLY 32행도 여기에 포함돼요.
- **게시 후 확인**: `postpublish_check.py`가 RESULT OK를 냈어요.
  - 부모 커밋은 955e1926이에요.
  - course.json sha256이 일치해요.
  - 5개 태그는 모두 원격 태그·과정의 pin·로컬 번들 세 곳에서 일치해요.
  - 수업 순서는 그대로예요.
  - 다른 행 변경 0, 과정 필드·미리보기 변경 0, 이력 +1이에요.
- **기존 태그·ID 보존**: 이전 태그는 바꾸지 않고 새 태그만 만들었어요. 바뀐 스텝은 새 ID를 받았고, 예전 ID는 수업 이력에 남아요. mixed의 기존 코드 문제 10개는 content.json에서 바이트 단위로 그대로예요.

## 판단이 필요한 것 1건

4묶음 변경 이력의 요약에 **「판단·용어 문제 75개」**라고 적었어요. 실제로는 28+23+9+15+5=**80개**예요. 게시 도구 로그도 「80 newly converted」로 찍었어요. 이 문구는 학생이 보는 과정 변경 이력에 이미 게시됐어요. 브랜치 커밋 9abaa387의 메시지에도 같은 오류가 있어요.

고치려면 이력 문구만 바꾼 과정 커밋을 한 번 더 게시해야 해요. 수업 행과 태그는 바뀌지 않아요. 승인된 게시 기준(「대상 행만 바뀜」)에 맞지 않는 게시라서 여기서 멈추고 결정을 기다려요.

## PR #41 머지 준비 상태

PR #41은 아직 draft예요. GitHub 상태는 OPEN, mergeable MERGEABLE, mergeStateStatus CLEAN이에요. 등록된 CI 체크는 없어요.

- **base**: main fd8107fb
- **merge-base**: fe496069
- **브랜치 커밋**: 7개(4묶음 9abaa387까지)
- **diff 규모**: 513파일, +40502/−21277

앱 번들 갱신 내용(merge-base 대비):

| 범주 | 파일 | 내용 |
|---|---|---|
| 앱 번들 과정 | `courses/redesigned-courses/engineer-practical.json`, `aice-associate.json` | 번들 30수업의 pin을 게시한 태그·sha256으로 갱신 |
| 앱 번들 수업 | `courses/redesigned/*.json` 20개 | 변환한 정처기·AICE 수업 본문(interaction 0) |
| 테스트 자료 | `tests/lesson-cases/*` 20개, `tests/fixtures/player-pilot/*/course.json` 18개 | 새 수업 본문 반영 |
| 원본 | `tools/redesigned_lessons/*/content.json`·`approved-prd.json` 20수업 | 새 코딩 스텝, PRD 범위·채점 문구 |
| 해설 캐시 | `narration_cache` | 바뀐 스텝만 교체(옛 ID 187개 삭제, 새 ID 187개 추가) |
| 변환 명세 | `tools/coding_conversions/*` | 새 10개, 수정 11개 |
| 도구 | `coding_conversion.py`, `publish-coding-issue12.py`, `publish-coding-issue12-diff.py`, `publish-coding-remaining.py` | 변환·게시 도구 |
| 카탈로그·과정 PRD | `tools/redesigned_courses/catalog.json`, `engineer/course-prd.json`, `engineer/lesson-challenges.json`, `aice/course-prd.json` | 카탈로그와 과정 PRD |
| 해설 설정 | `narration-review.json`, `narration-target-exceptions.json`, `narration-openings.json` | 해설 설정 |
| 기록 | `.scratch/coding-conversion-aice-engineer/*` | 계획·사후 확인 스크립트·이 보고서 |

공개 과정은 62수업이에요. 앱 번들에는 30수업만 들어 있고, 나머지 32수업은 원격 전용(REMOTE_ONLY)이에요. 번들 30수업의 pin(revision·sha256)은 원격 공개 과정의 같은 행과 같아요. 확인 스크립트가 local True로 확인했어요.

머지 전에 남은 것:

1. 위 「75개」 이력 문구를 고칠지 결정해 주세요.
2. draft를 해제하고 머지할지 결정해 주세요. 이 작업에서는 해제하지 않았어요.
3. 원하면 머지 전에 Rust 전체 테스트를 돌려 주세요. 이번에 돌린 것은 위 5개 테스트 대상뿐이에요.
