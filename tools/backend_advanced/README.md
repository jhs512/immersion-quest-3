# 백엔드 심화 로컬 코스

[승인 기획서](../../docs/curriculum/backend-advanced-review.md)와 [실습 자료](../../examples/backend-advanced/README.md)를 함께 관리한다. MQ는 설치 없이 답을 제출하는 연습을 채점한다. 외부 명령을 실행했는지는 채점하지 않는다.

[여섯 번째 수업 기획](../../docs/curriculum/backend-ddd-review.md)과 [강별 연결표](../../examples/order-payout/lessons.md)도 함께 확인한다. 여섯 번째 수업을 변경하면 build.py 실행 뒤 order_payout_map.py로 연결표를 갱신한다.

## 원본에서 앱까지

각 txt의 첫 줄은 제목, 설명, 출처다. #은 챕터, >는 단원이다. 문제 한 줄은 짧은 키, 목표, 상황, 질문, 모범 답안, 거절할 실습 예시, 재시도 안내, 풀이 순서로 적는다. 한 줄 입력은 양끝 공백을 제외하고 비교한다. 허용할 다른 표기는 §로 구분한다. JSON과 일부 코드의 공백 차이는 생성기가 추가로 허용한다. 슬래시는 명령이나 경로에 그대로 쓴다. 첫 문제 앞에는 수업 소개를 붙인다. 본질이 바뀐 문제에는 새 키를 준다. 제목을 바꿀 때에는 ids.json의 해당 챕터·단원 키도 함께 옮겨 기존 UUID를 유지한다.

build.py가 로컬 코스, 수업, 개인별 진도에 쓸 고유 코드, 검증용 코스와 채점 사례를 만든다. catalog.json은 build.rs가 읽는 추가 등록 목록이다. 버전 2는 기존 학습 목표와 문제 식별자를 유지한다. 게시 시 별도 --backend-advanced 옵션을 사용한다. 저장소 이름은 앱의 참조 형식에 쓰는 식별자다. 외부 저장소를 만들지 않는다.

## 검증

저장소 루트에서 실행한다.

```powershell
python tools/backend_advanced/build.py
python tools/backend_advanced/build.py --check
python tools/backend_advanced/order_payout_map.py --check
cargo test --test backend_advanced --test lesson_registry --test bundled_courses --test course_guide
cargo build --example validate_redesigned_lesson
$rows = (Get-Content tools/backend_advanced/catalog.json -Raw | ConvertFrom-Json).lessons
foreach ($row in $rows) {
    $key = $row.key
    target/debug/examples/validate_redesigned_lesson.exe "tests/lesson-cases/$key.json" "target/$key-evidence.json"
    if ($LASTEXITCODE -ne 0) { throw $key }
}
```

실제 화면은 디버그 빌드의 격리된 플레이어에서 확인한다. MOLIP_PILOT을 1로, MOLIP_PILOT_SELF_TEST를 해당 수업 키로 정한 새 프로세스에서 실행한다. 실행마다 target/pilot-native-result.json이 갱신된다. 실습 자료는 Maven 테스트와 실제 Kafka·Elasticsearch 응답으로 따로 확인한다.
