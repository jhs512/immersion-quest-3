# 이슈 #30 인프라 심화: Nginx 운영 설정 · 컨테이너 자원 한도

상위 #10. 선택 수업 두 개를 만들었다. 둘 다 기존 `docker` 런타임(Compose 스텝, lesson schema_version 2)만 쓴다. 새 라이브러리 묶음이나 앱 변경은 없다.

## 수업

| 수업 | 키 · 자리 | 스텝 |
| --- | --- | --- |
| Nginx 운영 설정 · 느린 앱 앞에서 무엇이 기다리나요 | `web-proxy-operations`, `web-name-routing` 바로 뒤 (선수: web-reverse-proxy, web-name-routing) | 1 upstream에 app2 더하기 → 2 점검할 app2에 `down` → 3 `proxy_read_timeout` 1s→10s로 504 없애기 → 4 `proxy_buffering off` → 5 `nginx -t`로 동료 파일의 철자 오류를 잡고, 받는 중인 10초 요청을 끊지 않고 reload → 6 종합(down + read timeout) |
| 컨테이너 자원 · 한도를 넘으면 무슨 일이 | `docker-resource-limits`, `docker-compose-db` 바로 뒤 (선수: docker-image-container, docker-compose-db) | 1 `mem_limit` 16m에서 137과 커널 기록 `oom_kill 1` → 256m → 2 한도는 두고 작업 조각 64→4MB → 3 `cpus` 0.05→1 → 4 resize의 `FROM`을 report와 같은 busybox 고정본으로 → 5 COPY 순서를 바꿔 tools.sh 레이어 공유 → 6 종합(메모리 한도 + COPY 순서) |

## 채점 방식과 시간 판정

스톱워치 값으로 합격을 가르지 않는다.

- **A**: nginx 접근 기록의 `status=`, 답한 앱(`app=`, 앱이 보낸 `X-App`), `up=`으로 채점한다. 4단계 버퍼링은 설정 파일(File 검사)과 progress 요청 기록으로 본다.
- **B**: 작업이 스스로 찍는 판정 줄(「작업 완료」, 「결과: 5초 안에 끝났어요」), 컨테이너 종료 코드, `docker compose config`의 한도 값, `docker history`의 레이어 순서로 본다.

CPU 판정 경계는 5초다. 시작 파일(0.05 CPU)은 12.6초, 정답(1 CPU)은 0.7초로 약 20배 차이가 난다. 반복 실행 기록은 `evidence/repeats.json`(`repeats.py`)에 있다.

## 실제 채점기 검증

`target/debug/examples/validate_redesigned_lesson.exe tests/lesson-cases/<key>.json evidence/<key>.validate.json`로 확인했다.

- 시작 파일은 모든 스텝에서 실패하고, 정답은 실제 터미널에서 통과한다.
- 기록된 오답은 거절되고, 다른 정답은 통과한다.
- 해설 시연의 각 명령 출력은 `tools/principles_lessons/recorded/<key>.json`의 구체적 패턴과 맞는다. 예: `up=504, 200 time=2.x`, `first=0.x total=4.x`, `2/3] COPY tools.sh … CACHED`, `커널 기록: oom_kill 1 … exited with code 137`. 패턴은 `patterns_from_evidence.py`로 첫 실행 출력에서 만들었고, 두 번째 실행에서 맞는지 확인했다.

| 수업 | 결과 파일 | 스텝 | 거절 오답 | 다른 정답 | 시간 | lesson sha256 |
| --- | --- | --- | --- | --- | --- | --- |
| web-proxy-operations | `evidence/web-proxy-operations.validate.json` | 6 통과 | 10 | 9 | 829.0s | 7fcb9ccd6796… |
| docker-resource-limits | `evidence/docker-resource-limits.validate.json` | 6 통과 | 9 | 6 | 385.3s | 28feac72166f… |

반복 실행(`evidence/repeats.json`, Windows 11 · Docker Desktop 29.8.1 linux/amd64, `all_stable: true`) 결과는 다음과 같다.

- 메모리 여섯 경우는 기본 swap과 swap 끔(`--memory-swap`=`--memory`)으로 각 10회씩 돌렸고, 종료 코드가 매번 같았다.
  - 16m/64MB와 16m/32MB는 137이었다.
  - 256m·128m/64MB와 16m/4·8MB는 0이었다.
- CPU는 다음과 같았고, 판정 줄이 한 번도 뒤집히지 않았다.
  - 0.05 CPU: 13.6~14.0초(5회)
  - 1 CPU: 0.6~0.7초(10회)
  - 2 CPU: 0.6~0.7초(10회)
- 첫 반복 실행 도중 Docker Desktop이 내려가 CPU 기록이 비었다. 엔진을 다시 띄운 뒤 전체를 다시 돌린 기록만 남겼다.

로컬 검사는 모두 통과했다.

- Python 검사: `test_lesson_registry`, `test_narration_openings`, `test_lesson_prd`, `test_narration_review`, `test_redesigned_highlights`
- 생성물 검사: `narrate.py --redesigned-git --check`(두 수업 모두 해설 0개 갱신), `build-redesigned-git.py --check`, `build-redesigned-course-bundle.py --check`, `build-kpc-course.py`
- cargo: `--test lesson_registry --test bundled_courses --test backend_journeys --test content_updates --test code_flow_policy`, `--lib course_authoring_tests`

## 해설과 실제 출력 대조

`dump_narration.py <key>`로 해설 문장과 실제 출력을 한 줄씩 대조했다. 고친 곳은 다음과 같다.

- B-6: 「resize는 COPY resize.sh부터 새로 만들어요」는 이전 빌드 캐시가 있으면 CACHED로 보여 사실이 아니었다. 「FROM 바로 다음이 COPY resize.sh예요」로 바꿨다.
- A 앱 응답: 「app2이 답했어요」의 조사가 어색해 「응답한 앱: app2」로 바꿨다.
- A-5 조심하세요: 실제 `nginx -t`가 넣은 파일(`health.conf:3`)까지 검사한다는 문장으로 바꿨다.

## 겹침 정리

- `research/network-docker-foundations-20261109`의 32개 후보(`docs/research/docker-network-foundations-2026-11-09.md`)는 네트워크 네임스페이스, 브리지, DNS 리졸버·포워더, 라우팅, 포트 공개를 다룬다. nginx 운영 설정이나 자원 한도·레이어 공유 후보는 없다. #27의 "Wrong upstream on forwarder"는 DNS 포워더의 upstream이고, nginx upstream과는 다른 주제다.
- 공개 docker-image-container(이슈의 공개 36)는 한 이미지 안의 쓰기 레이어와 같은 이미지 재빌드의 빌드 캐시를 다룬다. B는 **서로 다른 두 이미지**가 베이스와 공통 COPY 레이어를 함께 쓰는 조건(같은 고정 베이스, 공통 파일을 먼저 COPY)을 `docker history`로 비교한다. 쓰기 레이어·볼륨은 다루지 않는다.

## 알려진 한계

- A-4의 버퍼링은 첫 바이트 시간이 아니라 설정 파일과 요청 기록으로 채점한다. 해설은 실제 TTFB(4.0s → 0.003s)를 보여 준다.
- A-2: 시작 상태에서 실패한 요청이 10초 안에 다시 들어오면 nginx가 app2를 잠시 제외해 우연히 통과할 수 있다. 정답 확인은 `?n=4` 줄이 `up=200` 하나뿐인지로 본다.
- 504 대신 502가 나오는 Linux 환경이 있을 수 있다(연결 거절이 즉시 오는 경우). 채점은 `up=` 순서와 최종 `status=200`으로 하므로 결과에는 영향이 없고, 해설 문장만 다르게 보일 수 있다.
- Docker Desktop(Windows/Mac VM)과 Linux의 메모리 회계는 다를 수 있다. 그래서 16m/64MB(137)와 256m/4MB(완료) 사이를 크게 벌렸다.

## 파일

- 수업 원본: `tools/principles_lessons/w4_proxy_operations.py`, `d4_resource_limits.py`. 생성물은 `make.py --only web-proxy-operations docker-resource-limits`로 만든다.
- 게시 도구: `tools/publish-infra-deep-lessons.py`(기본은 계획만 보여 줌, `--publish`, `--verify-only`).

## CI

- 첫 Principles runtime(47688121984, ubuntu-24.04 실제 엔진)에서 docker-resource-limits 4단계가 실패했다. 리눅스 Compose의 빌드 완료 줄이 ` report  Built` 형식이라, Docker Desktop의 `Image …-report Built`에 맞춘 패턴이 맞지 않았다. 두 형식과 두 완료 순서를 모두 받게 패턴을 고쳤고, 로컬에서 다시 통과했다(412.6s). 같은 실행에서 web-proxy-operations는 PASS였다.
- 패턴을 고친 뒤의 Principles runtime(47693058623)
  - 첫 시도: docker-resource-limits가 1~5단계를 통과했다. 6단계는 주소 풀 소진(`all predefined address pools have been fully subnetted`)으로 실습 네트워크를 만들지 못했다. 실행기는 수업 4개를 동시에 검증하고, 수업마다 각 스텝의 실습 네트워크가 검증이 끝날 때까지 남는다(로컬 측정: 이 수업 하나에 최대 9개). 실패한 작업만 다시 돌렸다.
  - 두 번째 시도: 1단계 해설이 실패했다. 같은 OOM 종료(137)인데 `docker inspect`의 OOMKilled가 `false`로 나왔다(`false 137`). 앞의 실행들에서는 `true`였다. Docker는 OOMKilled를 비동기 OOM 이벤트로 채우기 때문에 실행마다 값이 달라질 수 있다.
  - 그래서 이 값으로 가르치지 않기로 했다. 대신 job.sh가 끝나지 못하면 컨테이너 안에서 자기 cgroup의 `/sys/fs/cgroup/memory.events`를 읽어 `커널 기록: oom_kill 1`을 찍게 바꿨다. 이 값은 커널이 직접 세는 값이라 늘 남는다.
  - 1단계의 `docker inspect` 시연은 뺐다. 목표 문장과 미리보기의 OOMKilled 표현도 「커널의 oom_kill 기록」으로 바꿨다.
- Player pilot(core·web·systems × Windows·macOS 15·macOS 15 Intel)의 실패는 모두 이 브랜치 전부터 있던 것이다.
  - core의 `engineer_c_arrays … reject: No guard`, Windows WebView, macOS 설치 교체 실패는 #28 실행 47683454507에도 같다.
  - web·systems의 `*_restore_student_state` 「Timed out: 이름 저장 후 시작」은 #31 실행 47669993873에도 같다.
  - 이 브랜치는 앱 코드를 바꾸지 않는다.
- 최종 Principles runtime(47704202427, 커밋 815fef96): web-proxy-operations와 docker-resource-limits를 포함한 모든 수업이 PASS였다.
- 같은 커밋의 Player pilot(47704237161)에서 실패는 위의 기존 실패뿐이었다. systems의 `engineer_test_integration_restore_student_state`가 main에서도 같은 「Timed out: 이름 저장 후 시작」으로 실패하는 것을 main에서 돌린 실행 47709008723(windows-latest, systems)으로 확인했다.

## 게시 (2026-12-07)

- 게시 직전에 공개본을 다시 받았다(f6ae177c, 76수업, #28 게시 뒤). 드라이런 결과는 다음과 같았고, 기존 참조·순서·미리보기·분류는 그대로였다.
  - 새 수업: 두 개
  - 바뀐 필드: `lessons`, `lesson_previews`, `scope_note`, `change_history`
- `require_publishable`: 두 수업 모두 통과했다(라이브러리 묶음 없음, lesson schema 2).
- 불변 태그를 만들었다.
  - `web-proxy-operations-1`(sha256 7fcb9ccd…)
  - `docker-resource-limits-1`(sha256 28feac72…)
- course.json 커밋은 edefce351e64이고 78수업이다.
  - web-proxy-operations는 55번(web-name-routing 뒤)이다.
  - docker-resource-limits는 67번(docker-compose-db 뒤)이다.
- 공개 course.json을 다시 받은 sha256은 `19c656ecdbe7784ee4769fc0c147a567ab60bae5c4f1fec8fdf3ec1ce8f135c3`이다. `--verify-only`와 raw 재다운로드 결과가 같고, 두 수업의 태그 바이트도 로컬과 같다.

## 공개 앱 build.206 확인

- 설치 파일 `molip-quest-3-windows-x64-setup.exe`의 sha256 `d312a5ee…`가 릴리스 SHA256SUMS와 일치했다. 설치된 실행 파일(sha256 `38baf4ac…`)은 이 설치 파일로 새로 깐 것과 같다. 앱 설정에도 「최신 버전입니다 · 빌드 206」이 보인다.
- 빈 데이터 폴더(`MOLIP_DATA_DIR`)로 앱을 띄우고 `molipquest://open?course=…&lesson=…` 링크로 두 수업을 열었다.
  - 「Nginx 운영 설정 · 느린 앱 앞에서 무…」: 수업 예고, 0%·0/6, 문제 1~3 제목이 보였다.
  - 「컨테이너 자원 · 한도를 넘으면 무슨…」: 수업 예고, 0%·0/6, 「메모리 한도와 OOM(137), CPU 한도와 처리 시간, 이미지 레이어 공유를 다뤄요」가 보였다.
- 수업 예고 화면은 학습 기록을 남기지 않는다(`preview_only`). 「학습 시작」은 누르지 않았다. 확인 뒤 과정 저장소의 이슈·댓글이 새로 생기지 않은 것을 확인했다(오너 계정 진도 없음).
