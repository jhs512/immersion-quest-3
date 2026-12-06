## aice-selection (aice-selection-7) — 필요한 배송을 고르고 요약해요 — 1/11
9. [choice|python] 함께 커지는 관계를 읽어요 → 함께 커지는 경향이 있어요
## aice-quality (aice-quality-7-spacing-20261103-todo-20261103) — 비거나 중복된 배송 자료를 살펴봐요 — 2/11
5. [choice|python] 모든 시간이 비어 있어요 → 관측값이 없어서 별도 기준이 필요해요
9. [choice|python] 멀리 떨어진 값도 사실일 수 있어요 → 기록의 뜻을 확인하고 처리 기준을 정해요
## aice-regression (aice-regression-7-spacing-20261103) — 거리에서 배송 시간을 예측해요 — 1/9
6. [choice|python] 실행 성공과 현실의 타당성은 달라요 → 아니요. 입력 범위와 결과의 뜻을 검토해요
## aice-models (aice-models-7-spacing-20261103) — 같은 배송 자료로 여러 모델을 비교해요 — 1/9
7. [choice|python] 중요도는 원인 증명이 아니에요 → 아니요. 학습 내부 중요도와 인과 증명은 달라요
## aice-tuning (aice-tuning-6-spacing-20261103) — 검증 자료를 지키며 설정을 비교해요 — 1/9
7. [choice|python] 최종 평가 표는 선택에 쓰지 않아요 → 아니요. 결과를 보고하고 추가 개발에는 새 검증 계획을 세워요
## aice-training (aice-training-7) — 학습 기록을 보고 개선 방법을 판단해요 — 1/9
2. [choice|python] 훈련과 검증이 다르게 움직여요 → 악화 신호를 확인하고 자료 관계와 학습을 함께 점검해요
## engineer-requirements (engineer-requirements-5-spacing-20261103-todo-20261103) — 요구사항 · 같은 재고 규칙을 확인해요 — 9/9
1. [choice|python] 모호한 요구를 확인 가능하게 바꿔요 → 요청 10개를 동시에 보내도 각 응답은 1초 이내여야 한다고 정해요
2. [choice|python] 기능과 품질 조건을 나눠요 → 전자는 기능, 후자는 성능에 관한 비기능 요구예요
3. [choice|python] 상충하는 업무 규칙을 발견해요 → 담당자와 상충을 해결하고 하나의 조건으로 명시해요
4. [choice|python] 요구와 테스트 사이 빈 연결을 찾아요 → 해당 요구를 검증하는 테스트와 추적 연결이에요
5. [choice|python] 행위자와 내부 모듈을 구별해요 → 시스템과 상호작용하는 관리자 역할이에요
6. [choice|python] 상태 변화에 맞는 모델을 골라요 → 상태와 전이를 보여 주는 상태 머신 모델이에요
7. [choice|python] 요구 검증과 코드 실행을 구별해요 → 요구가 실제 사용자 필요를 올바르게 표현했는지 확인해요
8. [choice|python] 바뀐 요구의 연결을 따라가요 → 그 요구에 연결된 설계·저장·검증 항목의 영향이에요
9. [fill_fields|python] 배송 요구와 검증·변경 영향을 연결하세요 → {"kind": "비기능 요구", "seconds": "1", "trace": "T2"}
## engineer-sql-change (engineer-sql-change-7-spacing-20261103-todo-20261103) — SQL · 같은 재고의 변경과 권한을 구별해요 — 2/11
9. [choice|sql] 조회에 필요한 권한만 골라요 → GRANT SELECT ON stocks TO reporter;
10. [choice|sql] 권한 회수와 데이터 삭제를 나눠요 → REVOKE SELECT ON stocks FROM reporter;
## engineer-db-storage (engineer-db-storage-6-spacing-20261103-todo-20261103) — DB · 종속·저장·조회 로직의 역할을 읽어요 — 19/19
1. [choice|python] 현재 자료와 업무 종속을 구별해요 → 아니요. 모든 합법 자료에 적용할 업무 규칙이 필요해요
2. [choice|python] 후보키의 최소성을 읽어요 → 아니요. 후보키는 최소 슈퍼키예요
3. [choice|python] 한 칸의 반복 항목을 나눠요 → 주문상품 한 행에 상품 하나를 담아요
4. [choice|python] 복합 키 일부에만 의존하는 값을 찾아요 → 상품 키가 있는 상품 표로 분리해요
5. [choice|python] 한 번 더 거친 종속을 나눠요 → 공급처와 전화는 공급처 표로 모아요
6. [choice|python] 3NF의 예외와 BCNF를 구별해요 → 3NF예요
7. [choice|python] 독립 조합이라는 조건을 읽어요 → 아니요. 비자명 다치 종속이 4NF 조건을 어겨요
8. [choice|python] 가짜 조합이 생기는 분해를 구별해요 → 아니요. 갑·남과 을·북이라는 가짜 조합이 생겨요
9. [fill|python] 조인 종속의 조건을 읽어요 → 조인 종속
10. [fill|python] 다중 분해의 정규형을 읽어요 → 5NF
11. [choice|python] 논리 구조와 물리 방법을 나눠요 → 물리 저장·접근 방법이에요
12. [choice|python] 인덱스의 선택과 비용을 읽어요 → 조회 이득과 변경 유지 비용·공간을 비교해요
13. [choice|python] 조회 계획과 결과를 구별해요 → 같은 자료·부하의 실행 계획과 측정값이에요
14. [choice|python] 정규화와 역정규화의 목적을 나눠요 → 변경 때 합계가 어긋나지 않을 관리 방법과 실제 이득이에요
15. [choice|python] 뷰와 복사 표를 구별해요 → 기본 표를 읽는 질의 정의예요
16. [choice|python] 함수와 프로시저 호출을 나눠요 → 함수는 SELECT 등의 식에서, 프로시저는 CALL로 불러요
17. [choice|python] 변경 사건과 트리거를 연결해요 → 삽입된 각 행의 사건에 연결돼요
18. [choice|python] 저장 로직의 실패 범위를 읽어요 → 제품의 오류·트랜잭션 규칙과 업무 원자성을 함께 봐요
19. [fill_fields|python] 주문 표의 종속·조회·변경 사건을 판단하세요 → {"normal": "제2정규형", "index": "product_id", "event": "트리거"}
## engineer-os (engineer-os-8-todo-20261103) — 운영체제 · 같은 작업의 시간과 자원을 읽어요 — 14/15
1. [fill|python] 도착 순서의 대기를 구해요 → 4
2. [choice|python] 같은 순서의 평균을 구해요 → 2
3. [fill|python] 짧은 작업부터 실행해요 → 2
4. [choice|python] 반환 시간과 대기를 나눠요 → 6
5. [fill|python] 같은 작업을 번갈아 실행해요 → 6
6. [fill|python] 주소를 페이지와 위치로 나눠요 → 2
7. [fill|python] 같은 위치를 물리 주소로 옮겨요 → 21
8. [choice|python] 없는 페이지와 교체를 나눠요 → 페이지 폴트예요
9. [choice|python] 오래 들어온 페이지를 골라요 → 페이지 1이에요
10. [fill|python] 최근 사용 이력을 반영해요 → 3
11. [choice|python] 교착 상태의 조건을 모아요 → 상호 배제·점유 대기·비선점·순환 대기가 있어요
12. [choice|python] 순환 대기를 막는 규칙을 읽어요 → 순환 대기예요
13. [choice|python] 예방과 회피를 나눠요 → 교착 회피예요
14. [choice|python] 실행과 I/O 대기를 나눠요 → 아니요. I/O 완료를 기다리는 대기 상태예요
## engineer-network (engineer-network-7-todo-20261103) — 네트워크 · 같은 창고의 주소와 전송을 읽어요 — 14/15
1. [fill|python] 프리픽스와 남은 비트를 나눠요 → 3
2. [fill|python] 전체 주소 수를 구해요 → 8
3. [fill|python] 블록의 마지막 주소를 구해요 → 15
4. [fill|python] 일반 호스트 수를 구해요 → 6
5. [fill|python] 마스크를 주소와 연결해요 → 248
6. [choice|python] 주소 하나의 소속을 확인해요 → 192.0.2.8
7. [fill|python] 더 작은 블록으로 나눠요 → 2
8. [choice|python] 점대점 주소의 예외를 읽어요 → 두 주소를 링크 양끝에 사용할 수 있어요
9. [choice|python] 이름 조회와 데이터 전송을 나눠요 → 도메인 이름 시스템(DNS)이에요
10. [choice|python] 스트림과 메시지 경계를 구별해요 → 아니요. TCP는 순서 있는 바이트 스트림이에요
11. [choice|python] 데이터그램의 보장 범위를 읽어요 → 데이터그램 단위예요. 도착·순서는 보장하지 않아요
12. [choice|python] 연결 준비와 업무 성공을 나눠요 → 아니요. 앱의 응답과 저장 결과를 확인해요
13. [choice|python] 다음 홉과 최종 목적지를 구별해요 → 목적지 프리픽스에 맞는 전달 경로예요
14. [fill|python] IPv6의 주소 길이를 읽어요 → 128
## engineer-ui (engineer-ui-4-spacing-20261103-todo-20261103) — 화면 · 같은 정정 요청을 끝까지 이어 봐요 — 9/9
1. [choice|python] 입력의 의미를 이름으로 보여 줘요 → 상품 ID·수량과 단위를 연결한 라벨이에요
2. [choice|python] 바뀌는 입력과 고정 안내를 나눠요 → 입력 중에도 확인할 라벨과 범위 안내를 두어요
3. [choice|python] 오류가 난 입력을 짚어요 → 수량은 1~9개라고 해당 입력을 짚어요
4. [choice|python] 동작 전에 작은 모형으로 확인해요 → 입력→검토→저장의 작은 프로토타입을 눌러 봐요
5. [choice|python] 키보드의 이동 대상을 확인해요 → 키보드로 필요한 기능을 수행할 수 없는 문제예요
6. [choice|python] 검토와 확정을 구별해요 → 검토 중인지 실제 접수·반영됐는지 상태를 구별해요
7. [choice|python] 뒤로 이동할 때 입력을 지켜요 → 기존 입력을 보존하고 필요한 수량만 고쳐요
8. [choice|python] 요구와 실제 화면을 연결해요 → 점원 역할로 입력·오류·검토·접수 흐름을 실제 확인해요
9. [fill_fields|python] 수량 입력 오류에서 다음 행동을 찾게 하세요 → {"field": "quantity", "min": "1", "state": "유지"}
## engineer-design (engineer-design-6-spacing-20261103-todo-20261103) — 설계 · 같은 창구의 모델과 패턴을 구별해요 — 28/28
1. [choice|python] 관계와 메시지 관점을 나눠요 → 타입·관계의 구조를 보여 주는 클래스 모델이에요
2. [choice|python] 같은 요청의 호출 순서를 읽어요 → 참여자 사이 메시지 순서를 보는 시퀀스 모델이에요
3. [choice|python] 한 요청의 상태 전이를 읽어요 → 상태와 사건에 따른 전이를 보는 상태 머신이에요
4. [choice|python] 소유 관계와 일반 연관을 나눠요 → 전체·부분의 소유와 수명 관계예요
5. [choice|python] 생성 결정을 하위 종류에 맡겨요 → 팩터리 메서드(Factory Method)
6. [choice|python] 함께 쓰는 제품군을 맞춰요 → 추상 팩터리(Abstract Factory)
7. [choice|python] 단일 인스턴스와 접근점을 읽어요 → 싱글턴(Singleton)
8. [choice|python] 구성 단계와 최종 표현을 나눠요 → 빌더(Builder)
9. [choice|python] 준비된 원형을 복제해요 → 프로토타입(Prototype)
10. [choice|python] 기대하는 호출 모양으로 바꿔요 → 어댑터(Adapter)
11. [choice|python] 두 변화 축을 따로 바꿔요 → 브리지(Bridge)
12. [choice|python] 낱개와 묶음을 같은 방식으로 다뤄요 → 컴포지트(Composite)
13. [choice|python] 한 객체의 책임을 덧붙여요 → 데코레이터(Decorator)
14. [choice|python] 복잡한 기능의 입구를 단순하게 해요 → 퍼사드(Facade)
15. [choice|python] 공통 자료와 개별 값을 나눠요 → 플라이웨이트(Flyweight)
16. [choice|python] 비싼 대상의 접근을 대신해요 → 프록시(Proxy)
17. [choice|python] 처리할 후보에게 차례로 넘겨요 → 책임 연쇄(Chain of Responsibility)
18. [choice|python] 실행 요청을 객체로 다뤄요 → 커맨드(Command)
19. [choice|python] 작은 규칙 언어를 해석해요 → 인터프리터(Interpreter)
20. [choice|python] 내부 저장 모양 없이 순회해요 → 이터레이터(Iterator)
21. [choice|python] 여러 참여자의 통신을 조정해요 → 미디에이터(Mediator)
22. [choice|python] 내부 상태를 보관해 돌아와요 → 메멘토(Memento)
23. [choice|python] 변경을 등록 수신자에게 알려요 → 옵서버(Observer)
24. [fill|python] 주문 상태별 행동을 나눠요 → State
25. [fill|python] 계산 방식을 같은 약속으로 바꿔요 → Strategy
26. [choice|python] 공통 처리의 골격을 남겨요 → 템플릿 메서드(Template Method)
27. [choice|python] 구조와 새 연산을 나눠요 → 비지터(Visitor)
28. [fill_fields|python] 배송 서비스의 세 변경 지점에 패턴을 고르세요 → {"price": "전략", "legacy": "어댑터", "notify": "옵서버"}
## engineer-server (engineer-server-6-spacing-20261103-todo-20261103) — 서버 · 같은 업무의 책임과 실행을 나눠요 — 23/23
1. [choice|python] 한 책임으로 관련 내용을 모아요 → 재고 정정에 관련된 처리만 모아요
2. [choice|python] 다른 모듈의 내부 변경을 줄여요 → 다른 모듈의 내부에 강하게 의존하는 관계예요
3. [choice|python] 약속된 인터페이스로 연결해요 → 필요한 조회·저장 약속을 명시한 인터페이스예요
4. [choice|python] 여러 화면의 같은 규칙을 모아요 → 공통 업무 규칙의 한 기준과 검증을 맞춰요
5. [choice|python] 책임과 의존을 함께 판단해요 → 관련 책임은 모으고 불필요한 내부 의존은 줄여요
6. [choice|python] 환경별 설정과 프로그램을 나눠요 → 환경별 설정과 적용 대상을 명확히 분리해요
7. [choice|python] 변경의 기준 버전을 구별해요 → 형상 항목의 식별·기준선·변경·상태를 관리해요
8. [choice|python] 실패한 배치의 재처리를 판단해요 → 이미 처리한 건의 식별과 중복 반영 방지 규칙이에요
9. [choice|python] 관찰한 실패와 원인을 나눠요 → 처리 대상·단계·예외·기대와 실제의 연결이에요
10. [fill|python] 정해진 시각의 묶음 작업을 이름 붙여요 → 배치 처리
11. [fill|python] 필요한 값의 전달을 이름 붙여요 → 자료 결합
12. [fill|python] 자료 구조의 전달을 구별해요 → 스탬프 결합
13. [fill|python] 상대의 처리 흐름을 지정해요 → 제어 결합
14. [fill|python] 공유 전역 상태의 의존을 읽어요 → 공통 결합
15. [fill|python] 다른 모듈 내부 접근을 읽어요 → 내용 결합
16. [fill|python] 관계없이 모인 기능을 읽어요 → 우연적 응집
17. [fill|python] 비슷한 종류로 묶인 기능을 읽어요 → 논리적 응집
18. [fill|python] 같은 실행 시점을 읽어요 → 시간적 응집
19. [fill|python] 처리 절차의 연결을 읽어요 → 절차적 응집
20. [fill|python] 같은 자료의 처리를 읽어요 → 통신적 응집
21. [fill|python] 앞 결과를 다음 입력으로 넘겨요 → 순차적 응집
22. [fill|python] 하나의 분명한 기능을 읽어요 → 기능적 응집
23. [fill_fields|python] 모듈 의존과 야간 묶음 작업을 판단하세요 → {"coupling": "스탬프 결합도", "cohesion": "시간적 응집도", "batch": "배치"
## engineer-interfaces (engineer-interfaces-6-spacing-20261103-todo-20261103) — 연계 · 같은 창고 요청의 약속을 읽어요 — 11/11
1. [choice|python] 같은 숫자의 단위를 확인해요 → 필드의 의미·단위·형식과 변환 규칙이에요
2. [choice|python] 문자열 숫자와 숫자 값을 구별해요 → 자료형·변환·잘못된 값의 거절 규칙이에요
3. [choice|python] 접수와 처리 완료를 나눠요 → 아니요. 접수와 완료 상태의 계약을 구별해요
4. [choice|python] 선택 필드와 필수 필드를 구별해요 → 필수 ID 누락을 규칙에 따라 거절해요
5. [choice|python] 명세 변경의 호환성을 확인해요 → 기존 소비자의 허용·거절 규칙과 버전 호환성이에요
6. [choice|python] 시간 초과와 미처리를 구별해요 → 아니요. 처리됐지만 응답만 못 받았을 수 있어요
7. [choice|python] 같은 값으로 맞추는 반복 효과를 읽어요 → 한 번 맞춘 것과 같은 7이에요
8. [choice|python] 증가 요청의 중복을 막아요 → 요청 ID와 처리 결과를 연결해 중복 반영을 막아요
9. [choice|python] 실패 기록을 같은 요청에 연결해요 → 같은 요청의 상관 ID와 처리 단계예요
10. [choice|python] 계약의 성공과 실패를 함께 검증해요 → 누락·잘못된 단위·중복·시간 초과와 결과 확인이에요
11. [fill_fields|python] 단위와 중복 요청의 효과를 계약으로 정하세요 → {"unit": "2.5", "state": "접수", "retry": "유지"}
## engineer-test-cases (engineer-test-cases-6-spacing-20261103-todo-20261103) — 테스트 · 같은 수량 규칙의 반례를 찾아요 — 9/9
1. [choice|python] 기대 결과를 요구에서 정해요 → 허용 범위 밖이므로 거절이에요
2. [choice|python] 같은 성질의 입력을 묶어요 → 동등 분할이에요
3. [fill|python] 허용 최솟값 바로 밖을 찾아요 → 0
4. [fill|python] 허용 최댓값 바로 밖을 찾아요 → 10
5. [choice|python] 잘못된 기대값을 바로잡아요 → 요구와 다른 기대 결과를 바로잡아요
6. [choice|python] 실패 현상과 결함을 구별해요 → 관찰한 동작은 실패, 잘못된 비교식은 원인 결함이에요
7. [choice|python] 재현에 필요한 조건을 남겨요 → 버전·준비 상태·입력 10·기대 거절·실제 허용이에요
8. [choice|python] 수정 확인과 영향 검사를 나눠요 → 수정이 기존 정상 동작을 깨지 않았는지 봐요
9. [fill_fields|python] 허용 범위의 양쪽 경계 밖 시험을 설계하세요 → {"low": "2", "high": "9", "regression": "회귀 테스트"}
## engineer-test-integration (engineer-test-integration-6-spacing-20261103-todo-20261103) — 테스트 · 같은 서비스의 연결과 범위를 읽어요 — 11/11
1. [choice|python] 한 모듈과 모듈 사이를 구별해요 → 두 모듈의 연결을 보는 통합 테스트예요
2. [choice|python] 아직 없는 하위 모듈을 대신해요 → 스텁이에요
3. [fill|python] 아직 없는 상위 호출자를 대신해요 → 드라이버
4. [choice|python] 실제 통합에서 달라질 조건을 읽어요 → 지연·오류·자료 형식·실제 상태 확인이에요
5. [fill|python] 실행한 문장 비율을 읽어요 → 2/3
6. [fill|python] 참 분기만 지난 비율을 계산해요 → 50
7. [choice|python] 문장과 분기를 구별해요 → 아니요. 문장은 실행해도 거짓 분기는 안 지났어요
8. [fill|python] 순환 복잡도의 주어진 그래프를 읽어요 → 3
9. [choice|python] 비교할 조건을 맞춰요 → 아니요. 자료·부하·환경 조건을 맞춰 비교해요
10. [choice|python] 병목을 확인한 뒤 바꿔요 → 호출·DB·대기 시간을 나눠 측정해 병목을 찾아요
11. [fill_fields|python] 분기 커버리지와 통합 대역을 판단하세요 → {"statement": "100", "branch": "50", "double": "스텁"}
## engineer-security (engineer-security-6-todo-20261103) — 보안 · 같은 재고 서비스의 경계를 지켜요 — 15/15
1. [choice|python] 신원과 권한을 구별해요 → 신원 확인과 기능 권한은 따로 판단해요
2. [choice|python] 화면 밖의 요청도 검사해요 → 직접 온 정정 요청도 권한을 검사해요
3. [choice|python] 업무에 필요한 권한만 줘요 → 조회에 필요한 범위만 허용해요
4. [choice|python] 거절 기본값을 읽어요 → 명시적으로 허용되기 전에는 거절해요
5. [choice|python] SQL과 입력값을 분리해요 → SQL 구조를 고정하고 매개변수로 값을 전달해요
6. [choice|python] 브라우저 출력의 문맥을 읽어요 → 텍스트로 출력하거나 HTML 문맥에 맞게 이스케이프해요
7. [choice|python] 입력 경계와 업무 조건을 나눠요 → 형식뿐 아니라 허용 범위도 검사해요
8. [choice|python] 오류 응답과 내부 기록을 나눠요 → 안전한 안내를 주고 내부 기록도 비밀을 가려요
9. [choice|python] 비밀번호 저장 방법을 골라요 → 고유 솔트와 비용을 조절하는 전용 해시를 써요
10. [choice|python] 같은 키와 키 쌍을 나눠요 → 대칭은 공유 비밀키, 비대칭은 관련된 키 쌍이에요
11. [choice|python] 해시와 암호화를 구별해요 → 비교 대상의 내용이 일치하지 않아요
12. [choice|python] 서명 검증의 기준을 읽어요 → 신뢰할 수 있게 확인한 서명자의 공개키예요
13. [choice|python] 보안 요구를 검사에 연결해요 → 점원의 직접 정정 요청이 거절되는 사례예요
14. [choice|python] 취약점 수정 뒤 영향을 확인해요 → 재현 사례와 기존 허용 동작을 다시 확인해요
15. [fill_fields|python] 주문 조회 경계에서 보안 검사를 구별하세요 → {"identity": "인증", "access": "인가", "injection": "SQL 인젝션"}
## engineer-build (engineer-build-6-todo-20261103) — 배포 · 같은 수정의 출처와 버전을 남겨요 — 11/11
1. [choice|python] 소스와 배포 파일을 구별해요 → 아니요. 필요한 빌드·패키징 절차를 확인해요
2. [choice|python] 검사한 소스와 결과를 연결해요 → 검증한 소스와 실제 빌드 출처를 맞춰요
3. [choice|python] 릴리즈 파일의 무결성을 확인해요 → 같은 내용인지 확인되지 않았어요
4. [choice|python] 설치 전제와 사용 방법을 나눠요 → 지원 환경·준비 도구·설치·시작 절차예요
5. [fill|python] 호환되는 결함 수정의 버전을 골라요 → 1.4.3
6. [fill|python] 호환되는 기능 추가를 구별해요 → 1.5.0
7. [fill|python] 호환되지 않는 변경을 구별해요 → 2.0.0
8. [fill|python] 버전 숫자의 비교를 읽어요 → 1.10.0
9. [choice|python] 변경 이력에 실제 영향을 적어요 → 0 재고가 비어 보이던 표시를 고쳤어요
10. [choice|python] 이전 릴리즈로 돌아갈 준비를 해요 → 이전 산출물·설정·복구 절차와 자료 호환성이에요
11. [fill_fields|python] 각 변경에 맞는 다음 릴리즈 버전을 정하세요 → {"patch": "2.4.8", "minor": "2.5.0", "major": "3.0.0"}
## engineer-mixed (engineer-mixed-7-todo-20261103) — 종합 · 같은 재고 보고의 답안을 연결해요 — 5/15
10. [choice|python] 요구에 빠진 검사를 찾아요 → 점원의 정정 요청을 거절하는 검사예요
11. [fill|python] 경계 바로 밖의 값을 적어요 → 13
12. [fill|python] 하위 호출 대역의 이름을 적어요 → 스텁
13. [choice|python] 수정과 검증의 출처를 연결해요 → B의 실제 결과를 다시 확인해요
14. [choice|python] 코드와 시험 범위의 관계를 읽어요 → 이번 문제의 목표와 조건에서 풀이를 확인했어요