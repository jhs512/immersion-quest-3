# Principles runtime CI 샤드 분할 기준

`.github/workflows/principles-runtime.yml`은 원리 수업을 실제 엔진(Docker·JDK·DB·nginx)으로 검사한다. 한 job에서 전부 돌리던 시절 수업이 늘어 56~57분이 걸렸고, run 47725195965(#27 PR)는 60분 job 제한에 걸려 취소됐다. 오너 결정(2026-12-07): 시간 제한은 늘리지 않고 job을 나눈다.

## job 구성

| job | 하는 일 | 제한 |
|---|---|---|
| `plan` | 플래너 단위 테스트, 수업 목록을 샤드로 나눠 matrix 출력 | 10분 |
| `engine-checks` | `docker_lab` 소유권·정리 테스트, Docker CLI 실습 터미널 테스트(수업과 무관하므로 한 번만) | 60분 |
| `lessons (shard n/N)` | 그 샤드의 수업을 `validate_redesigned_lesson`으로 4개씩 병렬 검사 | 60분 |
| `coverage` | 모든 샤드의 실행 기록을 모아 전체 수업과 대조 | 10분 |

## 분할 기준

- 수업 목록은 `tools/principles_lessons/make.py`의 `NEW_ORDER + LATER_ORDER + WEB_ORDER`다. 새 수업을 여기에 넣으면 다음 실행에서 자동으로 어느 샤드에 들어간다. 워크플로를 고칠 필요가 없다.
- 수업마다 예상 시간은 `tools/principles_lessons/ci_timings.json`의 측정값(초, 4개 병렬 실행 기준)이다. 측정값이 없는 수업은 600초로 본다.
- 예상 시간이 긴 수업부터 지금 가장 가벼운 샤드에 넣는다. 샤드 수는 `ceil(전체 예상 / 4800초)`에서 시작해, 모든 샤드의 예상 합이 4800초 이하가 될 때까지 늘린다. 4800초는 4개 병렬로 약 20분이라, 준비 단계(약 4분)와 cargo 캐시 미스, 느린 러너를 더해도 60분까지 여유가 크다.
- 수업 하나의 예상이 2400초를 넘으면 `plan`이 실패한다. 그런 수업은 어느 샤드에도 안전하게 들어가지 않으므로 수업을 나눈다.
- 같은 수업이 목록에 두 번 있거나 `tests/lesson-cases/<key>.json`이 없으면 `plan`이 실패한다.

상수는 `tools/principles_lessons/ci_shards.py` 맨 위(`SHARD_BUDGET_SECONDS`, `DEFAULT_SECONDS`, `MAX_LESSON_SECONDS`, `WORKERS`)에 있다.

## 누락·중복 방지

- `plan`이 만든 샤드의 합집합이 전체 목록과 같은지 계획 단계에서 확인하고, `tools/test_principles_ci_shards.py`가 실제 목록으로 같은 것을 검사한다.
- 각 샤드는 수업이 끝날 때마다 `target/principles-ran-shard-<n>.tsv`에 `수업 키, 걸린 초, 종료 코드`를 적어 증거 아티팩트로 올린다.
- `coverage` job은 그 파일들을 모아 누락, 두 번 실행, 목록에 없는 수업이 하나라도 있으면 실패한다. 출력에 `expected N, ran M (sum of shards)`와 샤드별 수업 수가 남는다.

## 예상 시간 갱신

`coverage` job 로그의 `measured seconds (for ci_timings.json)` 줄이 이번 실행의 수업별 시간이다. 새 수업이 들어왔거나 어느 샤드가 30분을 넘기 시작하면 그 값(여러 실행의 최댓값 권장)으로 `ci_timings.json`을 갱신한다. 로컬에서 `python tools/principles_lessons/ci_shards.py plan`으로 나뉘는 모양을 미리 볼 수 있다.
