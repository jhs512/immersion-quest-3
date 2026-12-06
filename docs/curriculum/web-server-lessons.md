# 웹서버 세 수업 (이슈 #29, #10 하위)

2026-12-06 오너 위임 결정(사람 검토 없이 진행, 실제 실행 근거로 보고)으로 웹서버 계획 W1~W9를 수업 세 개로 만들었다. W10(Docker 네트워크 안의 이름)은 공개 수업 `docker-network-ports`가 이미 다뤄 뺐다. 원본 계획은 `docs/curriculum/web-server-and-redis-foundations.md` 7절이다.

## 수업과 스텝

자바 과정에서 `docker-network-ports` 뒤, `sql-first` 앞에 선택 수업(`required: false`)으로 둔다. 진도 잠금은 없다.

| 수업 | 선수 | 스텝 |
| --- | --- | --- |
| `web-static-sites` 파일 제공 (A, W1~W3) | docker-network-ports, network-http | first-page → reload-config → config-test → path-status → two-ports → final-two-sites |
| `web-reverse-proxy` 리버스 프록시 (B, W4~W5) | web-static-sites | first-proxy → app-port → port-routing → final-port-proxy |
| `web-name-routing` 이름별 분배 (C, W6~W9) | web-reverse-proxy, network-dns | second-name → default-server → name-proxy-app1 → name-proxy-app2 → diag-name → diag-app-port → diag-missing-file → diag-stopped-app → final-name-routing |

- A: 파일 한 개를 보내는 가장 작은 상태에서 시작해, 설정 반영(reload), 설정 검사(`nginx -t`), 경로별 200/404(`try_files`), 포트로 사이트 두 개(`listen`)를 하나씩 더한다.
- B: 같은 자리에서 `root`를 `proxy_pass`로 바꿔 앞 서버가 뒤 앱(busybox httpd)에 다시 요청하게 하고, 앱의 포트 오해(80/8080)를 겪은 뒤 앞 포트별로 앱1·앱2를 나눈다.
- C: 같은 IP·같은 포트에 nip.io 이름 두 개(`app1-127-0-0-1.nip.io`, `app2-127-0-0-1.nip.io`)를 보내고 `server_name`·기본 서버(`default_server`)로 나눈 뒤 이름별로 앱에 프록시한다. 진단 네 가지(이름 오타, 앱 포트 오타, 없는 파일 경로, 멈춘 앱)는 각각 한 스텝이고, 마지막 문제는 두 고장을 한 설정에서 찾는다.

## 채점

- 새 플레이어 기능 없이 기존 Compose 터미널 검사(`running`, `logs`, `http`, `file`, `history`)만 쓴다.
- 준비된 `nginx.conf`는 고정 파일이다. 요청마다 `host= server= port= "요청" status= to=` 한 줄을 남기고, 채점은 `docker compose logs`의 이 줄로 실제 라우팅 결정을 읽는다. `proxy_connect_timeout 2s`로 멈춘 앱의 504가 2초 안에 나온다.
- 이름은 공개 DNS에 의존하지 않는다. 학습자는 `curl -H "Host: 이름"`으로 요청하고, 실제 nip.io 해석은 본문에서 선택 관찰로만 말한다.
- 호스트 포트는 `127.0.0.1::80`처럼 엔진이 고르는 빈 포트만 쓰고, 학습자는 `$(docker compose port web 80)`으로 찾는다. 고정 호스트 포트는 없다.
- 정리는 그 문제의 Compose 프로젝트만 대상으로 한다.
- 이미지: `nginx:1.28-alpine`, `busybox:1.36` (둘 다 기존 허용 목록에 digest로 고정돼 있다).

## 실제 Docker에서 확인한 것

- 멈춘 앱으로의 프록시는 연결 시간 초과 뒤 504다(기본 60초라 고정 설정에서 2초로 줄였다).
- nginx는 시작할 때 upstream 이름을 해석한다. 「멈춘 앱」을 파일로 준비하면 nginx 시작이 `host not found in upstream`으로 흔들려서, 이 스텝은 학습자가 직접 `docker compose stop app2` → 요청 → `start` → reload를 입력하고 본 상태 코드를 `answer.txt`에 적게 했다.
- `nginx -s reload`는 사실상 즉시 반영된다.
- 플레이어는 실습 파일을 새 임시 파일(권한 0600)로 쓰고 원래 이름으로 바꿔 저장한다(`src/docker_practice.rs`). Linux CI(run 47628709066)에서 이 때문에 두 가지가 깨졌다. `site.conf` 한 파일만 연결하면 컨테이너가 옛 파일을 계속 봐서 reload가 수정을 반영하지 못했고, nginx 작업 프로세스(nginx 사용자)가 0600 페이지를 읽지 못해 403이 났다. Windows Docker Desktop에서는 둘 다 드러나지 않았다. 고정 `nginx.conf`가 실습 폴더 전체(`.:/lab:ro`)에서 `/lab/site.conf`를 읽고 `user root;`로 실행하게 고쳤다. 앱은 바꾸지 않는다.

## 검증 근거

2026-12-06, Windows 11 + Docker Desktop, `examples/validate_redesigned_lesson`(실제 PTY 터미널, 실제 Docker·nginx). 각 문제마다 시작 파일 실패, 기록된 오답 거절, 다른 정답 통과, 정답 통과를 확인하고, 해설을 별도 해설용 프로젝트에서 재생해 명령마다 실제 출력을 `tools/principles_lessons/recorded/<key>.json`의 패턴과 비교했다.

| 수업 | 리비전 | 스텝 | 오답 거절 | 다른 정답 | 터미널 시도 | 시간 | 수업 파일 SHA256 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| web-static-sites | web-static-sites-1 | 6 통과 | 7 | 1 | 14 | 383s | `f5e8959b97af278e141a422992e6c240ee3b54ba6cf6ee953654229301e349b2` |
| web-reverse-proxy | web-reverse-proxy-1 | 4 통과 | 6 | 1 | 11 | 362s | `3070ba92e315d998363549ddee236dedb8c1ee89827b3e4ed8ecb4eb3a9aff46` |
| web-name-routing | web-name-routing-1 | 9 통과 | 12 | 4 | 25 | 840s | `81350d439dde504f63151135874817b2d2d425468b576cef26249df66df9d6c2` |

Linux: GitHub Actions `principles-runtime.yml`(ubuntu-24.04, 실제 Docker) run 47633973185가 커밋 `211837a`에서 기존 14수업과 함께 세 수업을 모두 통과했다(6·4·9 스텝).

검증 중 고친 것:

- `server_name _;`를 `default_server`와 함께 적은 다른 정답이 거절됐다. 로그의 `server=` 값이 `_`가 되기 때문이다. 기본 서버 판정은 이미 http 본문 검사가 하므로 로그 조건을 `host=shop-… server=`로 줄였다. 오답 두 개는 여전히 거절된다.
- 해설 문장을 실제 출력에 맞췄다. PC에 연결됐지만 nginx가 받지 않는 포트는 연결 실패가 아니라 응답 없이 끊긴다(Windows `curl: (52) Empty reply from server`, Linux `curl: (56) Recv failure: Connection reset by peer`). 해설은 특정 메시지를 읽지 않고 패턴은 둘 다 받는다, 멈춘 앱은 `504 Gateway Time-out`, 앱 포트 80은 기록에 `to=app1`로만 남고 오류 줄 끝에 `:80`이 보인다.
- 출력 패턴은 처음 재생의 실제 출력에서 만들고(`.scratch/issue-29-web-server/patterns_from_evidence.py`), 매번 달라지는 포트·컨테이너 IP·프로젝트 이름·시각·pid만 일반화했다. 오류 줄과 요청 줄의 순서는 바뀔 수 있어 마지막 요청 줄로 비교한다.
- 세 검증기를 동시에 돌렸을 때 A의 마지막 문제에서 `docker compose up -d --wait`가 빈 출력으로 실패한 적이 한 번 있다. 혼자 다시 돌리면 통과했다. 부하 때문으로 보지만 원인을 확정하지는 않았다.

회귀: `build-redesigned-course-bundle.py --check`(java-backend 62수업/557스텝), `narrate.py --redesigned-git --check`, `test_lesson_registry.py`, `test_lesson_prd.py`, 내용 검토 테스트들, `cargo test --test lesson_registry --test bundled_courses --test backend_journeys`, `cargo test --lib course_authoring_tests`가 통과했다. `test_lesson_registry.py`의 수업 수는 main에서 이미 112로 낡아 있었고(실제 113) 116으로 고쳤다.

재현: `python tools/principles_lessons/make.py --only <key>` → `python tools/build-redesigned-git.py --lesson <key>` → `make.py --only <key> --review` → 다시 build → `python .scratch/issue-29-web-server/register_web_lessons.py` → `python tools/build-redesigned-course-bundle.py` → `cargo run --example validate_redesigned_lesson -- tests/lesson-cases/<key>.json <evidence>.json`.

## 공개 계획 (아직 하지 않음)

작업 지시에 따라 공개 단계(새 리비전, 불변 태그, course.json 고정)는 보고 후 멈춘다.

- 리비전: `web-static-sites-1`, `web-reverse-proxy-1`, `web-name-routing-1`.
- 앱 릴리스: 필요 없다고 판단한다. 새 검사 종류나 플레이어 기능을 쓰지 않고, 이미지 두 개는 이미 허용 목록에 있다.
