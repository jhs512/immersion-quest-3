# 백엔드 심화 로컬 실습

기존 코스와 수업 ID를 유지한다. 개정 3에서 퀴즈를 실습으로 교체했다. 개정 4에서는 서버와 노드 조사로 바뀐 8단계만 새 ID를 받고 나머지 107단계는 유지한다. ids.json에서 퇴역한 문제 키를 없애지 않는다. 이전 수업 완료는 기록에 남고 실습 통과에는 사용되지 않는다.

## 빌드 222 이후의 서버 조회

Kafka와 Elasticsearch 네 수업만 개정 5로 올린다. 115개 단계 ID를 유지한다. 실행 허용은 현재 MQ 프로세스에서 계정·수업 ID·수업 개정별로 기억한다. 허용을 취소하면 셸과 조회 기록을 닫는다. Docker 자원과 학습 파일은 유지한다.

전용 터미널에서 학습자가 `docker compose ps`를 호출하면 앱에 내장한 live/stream/observe.py가 실제 표를 표시하고 Compose의 컨테이너 ID를 이용해 Docker inspect로 실행 상태를 읽는다. 임시 기록은 셸별로 분리한다. 검사할 때 현재 서버의 전체 ID, 시작 시각, 건강 상태, 로컬 포트를 다시 비교한다. 빌드 222의 server.json은 읽거나 지우지 않는다. 준비나 조회만으로는 자동 통과하지 않는다.

## 수업 구성

- live/stream에 Kafka와 Elasticsearch 네 수업, live/cluster에 kind 수업, live/commerce에 주문·정산 수업이 있다. JSON에는 단계별 목표와 학습자가 직접 실행할 절차를 적는다. check.py는 백엔드별 준비와 실제 판정을 담당한다.
- 학습자가 수업별로 실행을 허용하면 MQ가 폴더와 필요한 환경을 준비한다. Windows x64와 macOS arm64에서 필요한 경우 Python 3.13, kind, Maven을 해시로 확인해 앱 전용 경로에 푼다. Docker Desktop은 설치돼 있어야 하며 필요한 수업에서 기동을 요청한다. Spring은 JDK 21 이상, 주문 수업은 JDK 25, 쿠버네티스는 kubectl도 필요하다. MQ 터미널과 파일 편집에서 작업하고 실제 상태 검사로 확인한다. 준비 자체로는 통과하지 않는다. 작업 경로는 계정과 수업별로 나뉜다. 다시 준비해도 기존 작업은 덮어쓰지 않는다.
- 작성한 Java는 로컬 사용자 권한으로 실행된다. 악성 코드의 격리 환경을 제공하지 않는다. 프로그램, 편집기, 빌드 도구, 실습 폴더의 파일을 신뢰할 수 있는지 확인한다. 모르는 프로젝트를 가져오거나 개인 키를 넣지 않는다. 검사 대상은 Docker Desktop의 실습 자원과 프로젝트 내부 테스트다. 클러스터는 임시 이름과 별도 접속 파일을 쓴다. 결제는 모의 승인만 사용한다.
- 종강 전에 정리 스텝까지 진행한다. 중간에 그만두면 해당 실습의 마지막 안내를 먼저 읽고 정리한다. 실습 파일은 편집 내용 보존을 위해 자동으로 지우지 않는다.

## 호환성과 배포

지원 하한은 빌드 203이다. 형식 2의 Python 검사에 업데이트 필요 오류를 넣어 이전 앱에서 일반 제출로 성공할 수 없게 한다. 새 앱은 등록된 개정과 원본 바이트가 모두 일치해야 로컬 실습으로 읽는다. 실제 판정은 앱 바이너리에 포함된 코드와 스텝 매핑만 사용한다. 원격 본문 또는 입력 문자열을 명령으로 실행하지 않는다. 수업 정의와 검사기 변경은 앱 릴리스가 필요하다.

1. python tools/backend_advanced/build.py 및 python tools/backend_advanced/order_payout_map.py를 실행한다. 각각 --check를 붙여 재현성을 검사한다.
2. cargo test --test backend_advanced --test lesson_registry --test bundled_courses 및 전체 이력이 있으면 cargo test --test backend_upgrade -- --ignored를 실행한다.
3. 로컬 Docker Desktop과 개발 도구를 준비하고 각 live 하위 폴더의 prove.py로 실동작을 검증한다. 검증 스크립트는 실제 로컬 자원을 사용한다. MOLIP_PILOT=1, MOLIP_PILOT_SELF_TEST=수업키로 디버그 앱 화면도 확인한다. MOLIP_LIVE_DOCKER_PROBE=1이면 Windows 카프카 첫 두 단계에서 서버 자동 준비, 중단·복구, 파일 편집, 셸 변수 유지, 상태 검사와 정리를 확인한다.
4. python tools/publish-redesigned-courses.py --backend-advanced로 준비한다. 정식 앱 설치 파일과 동일한 수업이 공개된 후에만 --publish를 추가한다. 222의 원본 해시가 다르면 중단한다. 기존 태그를 변경하지 않고 수업 태그 확인이 모두 끝난 후 코스를 갱신한다.
