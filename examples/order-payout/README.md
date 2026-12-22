# 주문 한 건이 정산되기까지

[슬로그 14873](https://www.slog.gg/p/14873)의 [50강 예제](https://github.com/jhs512/p-14116-1/tree/0050)를 MQ 수업용으로 고쳤어요. [50강과 문제 번호를 연결한 표](lessons.md)에서 궁금한 코드를 바로 열 수 있어요.

## 첫 실행

MQ의 실습 폴더 준비를 누르면 이 프로젝트에 단계별 연습 파일이 더해져요. 아래는 예제 원본을 따로 실행할 때의 안내예요. 이 앱은 내 컴퓨터 안에서만 실행해요. 결제는 가짜 승인으로 진행해요. 외부 결제 키나 카드 정보를 넣지 마세요.

1. [JDK 25](https://adoptium.net/temurin/releases/?version=25)를 설치해요. JDK는 자바 코드를 만들고 실행하는 도구예요.
2. Windows 파일 탐색기에서 이 README가 있는 폴더를 열어요. 빈 곳에서 우클릭하고 터미널에서 열기를 골라요. 아래 명령을 한 줄씩 쓰고 Enter를 눌러요.
3. 첫 줄에서 25가 보이는지 확인해요. 둘째 줄에 gradlew.bat이 있어야 해요. 셋째 줄에서 Gradle 9.2.1과 JVM 25를 확인해요. JVM은 자바 프로그램이 실행되는 환경이에요. 처음에는 도구를 받느라 시간이 걸려요.

```powershell
java -version
dir
.\gradlew.bat --version
```

버전이 다르면 JDK 25의 설치 위치와 JAVA_HOME을 확인해요. 터미널을 닫고 다시 열어요. macOS와 Linux에서는 아래 명령의 .\gradlew.bat을 sh gradlew로 바꿔요.

## 짧은 코드로 먼저 확인해요

[BoundaryPracticeTest](src/test/java/com/back/BoundaryPracticeTest.java)를 열어요. 테스트는 우리가 예상한 값과 실행 결과를 비교해요. 우선 서버를 켜지 않고 한 파일만 확인해요.

```powershell
.\gradlew.bat test --tests "*BoundaryPracticeTest"
```

1. **4강에서 6강까지** score에서 원래 방식은 3점, 바꾼 방식은 5점이에요. pointsPerPost를 7로 고쳐요. 두 값 중 무엇이 바뀔지 예상하고 같은 명령을 실행해요. 뒤쪽만 7이 돼서 기존 기대값 5와 달라져요. 정책을 5로 되돌리고 다시 통과시키세요.
2. **13강에서 14강까지** directTip은 회원을 받아요. reply는 팁을 요청하는 동작을 받아요. 두 번째에 넘긴 60일만 30일로 바꿔 봐요. 어느 응답이 달라지나요? 실행한 뒤 60일로 되돌려요. 실제 앱은 회원 API에서 팁을 받아요.
3. **35강에서 38강까지** shortfallBefore는 요청 이벤트를 만들어야 불러요. shortfallAfter는 숫자만으로 불러요. 마지막 잔액 20000을 19000으로 바꿔요. 1000원이 모자란다는 결과를 확인하고 원래 값으로 돌려요.

이 파일에서는 코드가 서로를 어떻게 부르는지만 비교해요. 실제 저장과 알림은 다음 단계에서 확인해요.

## 한 주문을 끝까지 따라가요

```powershell
.\gradlew.bat clean test bootJar
```

clean은 이 예제의 이전 빌드 결과를 치워요. test는 예상과 실제를 비교해요. bootJar는 실행할 파일을 만들어요. 마지막에 BUILD SUCCESSFUL이 보이면 성공이에요. 실패하면 build/reports/tests/test/index.html에서 처음 실패한 검사를 열어요. 테스트는 18281번을 사용해요. 다른 앱이 이 번호를 쓰고 있다면 그 상태에서 실행하지 마세요.

[통합 테스트](src/test/java/com/back/OrderPayoutIntegrationTest.java)를 열고 다음 숫자가 어디서 나오는지 찾아요.

|확인할 일|예상한 기록|
|---|---|
|누가 댓글 7을 썼나요?|예제는 user3예요. 세 사람의 점수는 11, 9, 6이에요. 교안에서 user1로 쓰면 12, 9, 5예요.|
|장바구니가 비었나요?|주문으로 옮긴 뒤 첫 장바구니만 네 개를 다시 담아요. 세 개의 품목 수는 4, 0, 0이에요.|
|주문 1번 금액은 얼마인가요?|10000원, 15000원, 20000원, 25000원을 더해 70000원이에요.|
|결제 직후에는요?|구매자 230000원과 임시 보관 70000원이에요. 초기화가 끝나면 이미 정산까지 진행돼요.|
|정산 뒤에는요?|판매자 몫은 40500원과 22500원이에요. 수수료 7000원은 2500원과 4500원으로 나뉘어 지급돼요. 보관 잔액은 0원이에요.|
|수집은 몇 건인가요?|47강은 먼저 네 건을 모아요. 최종 예제는 여덟 후보 중 두 건만 먼저 모아서 배치가 여섯 건을 더 써요.|
|같은 주문에 두 번 요청하면요?|이미 끝난 주문은 추가 승인과 출금 없이 거절해요. 잔액 부족으로 실패한 주문은 요청 표시를 비운 뒤 다시 시도해요.|

[예약 테스트](src/test/java/com/back/PayoutScheduleTest.java)는 서울 시각을 고정해요. 01시, 04시, 22시에 서로 다른 값을 만드는지 확인해요. 같은 날 22시 5초에 다시 불러도 같은 회차예요. 실제 예약 시간을 기다리지 않아요.

## 직접 서버를 켜요

```powershell
.\gradlew.bat bootRun
```

이 창은 그대로 두고 배치 로그의 COMPLETED를 찾아요. 기본 실행은 시작 자료를 넣고 한 번 정산해요. 운영용 예약은 켜지 않아요. H2는 메모리 안에서만 데이터를 보관해요.

새 PowerShell 창에서 1번 주문의 품목을 확인해요.

```powershell
$items = Invoke-RestMethod http://127.0.0.1:18081/api/v1/market/orders/1/items
$items.Count
```

4가 보여야 해요. 처음 창에서 Ctrl+C를 눌러 앱을 종료해요. 다시 시작하면 연습 자료가 새로 만들어져요. MQ의 문제 진도는 유지돼요.

## 예제 변경 기록

원본 태그 0050의 커밋은 62f6e8ba727078af3de7be34b105bd6927b63b62예요. 원본의 자바 백엔드와 Gradle 래퍼를 가져왔어요. 화면 코드는 없어요.

- Spring Boot 4.0.1에서 [4.2.1](https://github.com/spring-projects/spring-boot/releases/tag/v4.2.1)로 올렸어요. 의존성 관리에 따라 Framework 7.1.1, Batch 6.1.1을 사용해요. JDK 25와 Gradle 9.2.1은 유지해요. 실행 기록을 위해 JDBC용 Batch 스타터를 사용해요.
- 원본의 최종 단계는 이미 JobOperator.start를 사용해요. Batch 6에서 폐기 예정인 JobLauncher를 쓰는 예전 예제와 구분하세요. 자바 컴파일러가 폐기 예정 API 사용을 발견하면 빌드가 실패하도록 설정했어요. 실제 버전은 아래 명령으로 확인해요.
- Cart.clearItems에서 목록과 개수를 함께 비워요. 실패 문구의 숫자 자리와 충전 후 부족액을 고쳤어요. HTTP 조회가 끝난 주문은 결제 거래에서 다시 읽어요. 거절은 HTTP 400으로 응답해요. 실습 키 practice-ok만 승인하고 결제사에는 접속하지 않아요.
- 같은 회차의 순차 재시도와 새 회차를 구분해요. 동시 결제나 실제 지급 중 장애의 복구를 보장하는 운영용 구현은 아니에요.

```powershell
.\gradlew.bat dependencyInsight --configuration runtimeClasspath --dependency spring-context
.\gradlew.bat dependencyInsight --configuration runtimeClasspath --dependency spring-batch-core
```
