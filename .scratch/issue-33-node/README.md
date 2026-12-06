# 이슈 #33 Node 심화 · 이벤트 루프와 역압 — 검증 근거

상위: #10 분할 계획(PR #20의 `.scratch/issue-10-backlog-split/issues/13-node-event-loop-backpressure.md`). 2026-12-06 오너 위임 결정으로 사람 검토 없이 진행했다. 22개 초안 원본은 없어서 새로 썼다. 삭제된 「Node worker」 수업(#11, `node-cpu-offload`)은 복구하지 않았다.

## 수업

| 키 | 제목 | 스텝 | 런타임 |
| --- | --- | --- | --- |
| `node-event-loop` | 이벤트 루프 · 먼저 적은 코드가 먼저 실행되지 않아요 | 6 (마지막은 도전) | `javascript` (앱이 찾은 Node, `main.js` 하나, CommonJS) |
| `node-backpressure` | 역압과 대기 상한 · 받는 쪽이 느릴 때 | 6 (마지막은 도전) | 〃 |

- 원본 모듈: `tools/principles_lessons/n1_node_event_loop.py`, `n2_node_backpressure.py`. `make.py`의 `MODULES`와 `LATER_ORDER`에 넣어 principles-runtime CI가 같은 실제 엔진으로 검사한다.
- 수업 형식(schema_version)은 2다. 새 런타임·라이브러리 묶음·앱 릴리스가 필요 없고, 옛 앱(build.203)도 받을 수 있다.
- 판정은 시간 측정이 아니라 출력 순서·바이트 수·동시 실행 수·거절 수다. 정답과 대안 정답은 Node가 보장하는 순서만 쓴다: 지연이 같은 타이머끼리의 예약 순서, 마이크로태스크와 nextTick이 타이머보다 먼저, CommonJS에서 nextTick이 Promise보다 먼저, `setImmediate` 차례의 FIFO. 느린 소비자도 조각마다 `setImmediate` 한 바퀴다.
- `setTimeout`과 `setImmediate`의 상대 순서처럼 메인 코드에서 정해지지 않는 순서는 정답·오답에 쓰지 않았다. 예외는 `split-long-work`의 대안 정답 `setImmediate` 하나다. 조각 계산(200만 번 나머지 연산)이 1ms보다 길어서 헬스 체크 타이머가 늘 먼저 만료된다. 20회 반복에서 바뀌지 않았다.
- 배치: 공개 과정 맨 끝(`java-react` 뒤)에 A, 그 뒤에 B. 공개 과정의 JavaScript 기초(`web-todo-dom`, 75번)는 저장소 카탈로그에 없는 운영 수업이라 과정 참조의 선수에는 `network-tcp`만 둔다(B는 A와 `network-tcp`). JavaScript 기초는 PRD의 선수 지식에 적었다. 선수는 진도 잠금이 아니다.
- 분류는 기존 `network`(네트워크)다. 새 분류를 만들면 공개 course.json의 `categories`가 바뀌어 게시 범위를 벗어나기 때문이다.

### 수업 A `node-event-loop`

| 스텝 | 새 개념 | 고칠 줄 | 이슈 범위 |
| --- | --- | --- | --- |
| 1 `timer-after-sync` | 0ms 타이머 콜백은 지금 코드 뒤, 예약 순서대로 | 1 | 동기 코드 → setTimeout |
| 2 `await-then-start` | await 뒷부분은 나중, async 함수의 Promise에 then | 2 | Promise |
| 3 `microtask-starves-timer` | 마이크로태스크가 큐를 비울 때까지 타이머를 막음 | 1 | Promise 마이크로태스크 |
| 4 `nexttick-ready` | nextTick은 이미 걸린 Promise 작업보다도 먼저 | 1 | process.nextTick |
| 5 `split-long-work` | 긴 동기 작업이 0ms 타이머도 막음, 타이머로 조각내기 | 1 | 긴 동기 작업이 타이머를 막음 |
| 6 `event-loop-challenge` | then·nextTick·조각 나누기를 한 서버 시작 순서에 | 3 | 도전 |

### 수업 B `node-backpressure`

| 스텝 | 새 개념 | 고칠 줄 | 이슈 범위 |
| --- | --- | --- | --- |
| 1 `write-returns-false` | write()의 반환값(highWaterMark 16바이트), false여도 버리지 않음 | 2 | write() 반환값 무시 → 메모리에 쌓임 |
| 2 `await-drain` | false면 `await once(out, 'drain')` | 1 | drain 기다리기 |
| 3 `limit-concurrency` | 세마포어 acquire·release로 동시 2개 | 2 | 동시 작업 수 제한 |
| 4 `release-in-finally` | 실패해도 finally로 자리 돌려주기 | 3 | 〃 |
| 5 `bounded-queue` | 줄이 maxQueue면 실패한 Promise로 바로 거절 | 1 | 대기열 상한 초과 시 거절 |
| 6 `bounded-upload-challenge` | drain·await acquire·대기열 상한을 한 업로드 서버에 | 3 | 도전 |

## 실제 채점기 검증 (`cargo run --example validate_redesigned_lesson`)

| 키 | lesson sha256 | 스텝 | 거절 오답 | 통과 대안 정답 | 시간 |
| --- | --- | --- | --- | --- | --- |
| node-event-loop | `08500e2166b2…` | 6 | 14 | 7 | 7.4s |
| node-backpressure | `fdbcd635d12e…` | 6 | 13 | 6 | 6.9s |

결과 파일: `evidence/<key>.validate.json`·`.validate.log`. 시작 코드는 모든 스텝에서 실패하고 정답은 통과한다. 테스트 입력은 스텝마다 2~4개다. 일부 입력에서는 시작 코드도 맞는다(예: `await-drain`의 `3 4`는 false가 한 번도 안 나옴). 그런 입력은 정상 경우를 확인하려고 둔 것이고, 같은 스텝의 다른 입력에서 시작 코드가 실패한다.

실제 실행에서 거절되는 오개념 오답:

- A1: 개수를 타이머 밖에서 미리 읽기(`const count = saved.length`), 요약 타이머를 반복문보다 먼저 예약.
- A2: 서버 시작을 0ms 타이머로 미루기(캐시는 통과, 디스크 5ms에서 null), 맨 위 `await load()`(이 CommonJS 파일에서 오류).
- A3: 다음 확인을 `process.nextTick`·`queueMicrotask`로 예약(1000번 확인해도 응답 없음).
- A4: 준비 알림을 `Promise.resolve().then`·`setTimeout`으로 미루기(인사가 먼저 나가 「준비 전이라 못 보냄」), `process.nextTick(this.announce)`(this가 없어 오류).
- A5: `Promise.resolve().then`·`process.nextTick`으로 다음 조각 예약, `async function run`으로 바꾸기(헬스 체크가 맨 뒤).
- A6: 서버 시작을 0ms 타이머로(디스크에서 `routes.join` 오류), 조각을 Promise로 잇기.
- B1: 쓰기 전에 `writableLength < 16` 계산(조각 4가 true), `out.writable`(늘 true).
- B2: if 없이 매번 drain 기다리기(요약 없이 끝남), `await` 빠진 `once`(400바이트 쌓임).
- B3: `await` 빠진 `sem.acquire()`(최대 동시 5), release 빠뜨리기(요약 없음).
- B4: 빈 catch로 오류 삼키기(실패 0), 실패할 때만 release(성공한 작업의 자리가 사라짐).
- B5: `>`로 비교(줄 3), 실행 중까지 줄로 세기(기다리면 될 요청까지 거절).
- B6: await 없는 acquire + 거절(처리되지 않은 거절로 오류), drain 빠뜨리기, `>`로 비교.

## 반복 실행 (출력이 바뀌지 않음)

`node` v24.22.3(Windows)로 정답을 입력마다 20번씩 실행했다. 수업 A 16개(정답×입력), 수업 B 19개 모두 20번 다 같은 출력으로 통과했다. 기록된 오답·대안 정답도 20번씩 실행해 결과(거절/통과)가 한 번도 바뀌지 않았다(FLAKY 0). 근거 스크립트는 `evidence/repeat-20.txt`에 요약했다. macOS·Linux는 아래 CI로 확인한다.

## 해설 재생 (`tools/principles_lessons/record.py`)

`replay_lesson_outputs`로 재생했다: A 6스텝·21답안, B 6스텝·19답안, 보고된 문제 없음. 기록은 `tools/principles_lessons/recorded/<key>.json`. 해설의 결과 문장을 녹화된 실제 출력과 한 줄씩 대조했다. 예: A1 「접수 세 줄 다음에 저장된 주문 0건이 나왔어요」, A3 「1000번 확인했지만 응답이 없다고 나왔어요」, B2 「최대 대기 400바이트예요」→「이제 최대 대기가 16바이트예요」, B6 「최대 대기는 36바이트로 줄었어요. 대신 최대 동시가 6이에요」.

## 로컬 검사

- `cargo test --test lesson_registry --test bundled_courses --test backend_journeys`, `cargo test --lib course_authoring_tests`: 통과(과정 69수업, 등록 123수업, 1195스텝).
- `cargo test --lib js_trace::tests::every_javascript_step_traces_its_starter_and_solution_like_the_grader -- --ignored`(Node 24): 통과(152초). 새 12스텝의 코드 흐름 보기 추적 출력이 채점기 출력과 같거나 그 앞부분이다.
- `build-redesigned-git.py --check`, `build-redesigned-course-bundle.py --check`, `build-kpc-course.py`, `narrate.py --check`: 통과.
- `test_narration_openings`(1195), `test_lesson_registry`(123), `test_lesson_prd`, `test_redesigned_highlights`, `test_narration_review`, `test_library_set_support`: 통과.
- 해설 의미 검토(`make.py --review`, 작성자 문맥 검토, 사람 검토 아님): 모든 「조심하세요」와 양보 연결 문장에 메모를 남겼다.
- 문제 소개: `false를 받으면 drain까지 기다리세요`는 자동 소개를 만들 수 없어 `tools/narration_openings.py`의 `OVERVIEWS`에 한 줄 썼다.
- 발음 검토(`docs/speech-pronunciation-review.json`): 이 두 수업에서만 나온 새 항목 13개에 as-written 결정을 남겼다(A2·A3, CommonJS·Error, 메서드 9개). `1/3`이 「3분의 1」로, `main.js`가 「메인.js」로 읽히는 문장은 해설·본문에서 그 표기를 빼서 없앴다. `assets/speech/pronunciation-review.test.mjs`의 실패 3건은 main(HEAD 임시 worktree)에서도 같은 내용으로 실패하는 기존 실패다(차이는 파일 경로뿐).
