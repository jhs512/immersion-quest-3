# 백엔드 심화 실습 준비 자료

주문을 Kafka로 주고받고, 상품을 Elasticsearch로 찾는 실습 프로젝트예요. 스프링 부트 Maven 프로젝트 하나로 두 실습을 모두 돌릴 수 있어요.

- 주문 실습: KafkaTemplate으로 주문 A, B를 보내고 @KafkaListener 두 개가 받아요.
- 검색 실습: ElasticsearchOperations로 상품을 저장해요. 그다음 동의어(synonym_graph)와 초성 앞부분(prefix)으로 찾아요.

## 실습 데이터는 따로 써요

실행할 때마다 이름이 새로 만들어져요. 예를 들어 `practice-orders-1a2b3c4d`처럼요. 토픽·그룹·인덱스가 다른 데이터와 섞이지 않아요. 실행이 끝나면 그 실행에서 만든 토픽과 인덱스만 지워요.

서버는 이 폴더의 `compose.yaml`로 켜요. 이 컴퓨터 안에서만 열리는 포트(19092, 19200)를 써요. 다른 프로그램이 쓰는 9092, 9200과 겹치지 않아요.

쿠버네티스는 [전용 실습 안내](kind.md)를 열어 보세요. 아래 서버를 켤 필요가 없어요.

## 준비할 것

Windows에서 이 파일이 있는 폴더를 열어요. 빈 곳을 우클릭해 터미널에서 열기를 골라요. PowerShell에서 한 줄을 입력하고 Enter를 눌러요. `dir` 결과에 pom.xml과 compose.yaml이 있는지 확인해요. 없으면 폴더를 다시 열어요.

처음이라면 [JDK](https://adoptium.net/temurin/releases/?version=21), [Maven](https://maven.apache.org/install.html), [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/)을 차례로 설치해요. 설치 뒤에는 터미널을 다시 열어요. 각 도구를 하나씩 확인해요.

1. JDK 21 이상이에요. 자바 개발 도구죠. `java -version`을 실행해 버전 숫자를 확인하세요.
2. Maven이에요. 자바 프로젝트를 빌드하는 도구예요. `mvn -v`를 실행해 버전이 나오는지 확인하세요.
3. Docker Desktop이에요. 설치한 뒤 앱을 켜 두세요. `docker version`을 실행하세요. Client 아래 Server 항목까지 보여야 서버를 켤 수 있어요.

## 1. 서버 켜기

이 폴더에서 PowerShell을 열고 실행하세요.

```powershell
docker compose up -d kafka
```

이 명령은 주문 실습용이에요. 검색만 연습하려면 대신 `docker compose up -d elasticsearch`를 실행해요. 한 번에 서버 하나만 켜도 돼요. `docker compose ps`에서 고른 서버가 Up인지 봐요. 준비에 시간이 걸릴 수 있어요. Exited라면 `docker compose logs --tail 30`에서 종료 원인을 확인해요. 이 실습은 개인 PC의 로컬 Docker에서만 진행해요.

> 조심하세요. 서버가 다 켜지기 전에 앱을 실행하면 접속 오류가 나요. 잠깐 기다렸다 다시 실행하면 돼요.

### 카프카 기초에서 같은 주문을 다시 읽어요

Docker만 있으면 돼요. Kafka가 켜진 상태에서 먼저 예상해 봐요. 배송 팀이 A를 읽고 나서 B를 넣어요. 같은 팀이 다시 시작하면 무엇을 읽을까요? 새로 온 통계 팀은요?

```powershell
./orders.ps1
```

배송은 처음에 0번 A를 읽어요. 다시 시작하면 1번 B를 읽어요. 통계는 0번 A와 1번 B를 모두 읽어요. orders.ps1에서 Send-Order B의 B를 C로 바꾸고 다시 실행해요. 어느 두 줄이 달라지나요? 확인한 뒤 B로 되돌려요. 실행마다 빈 토픽을 만들고 마지막에 지워요.

### 엘라스틱서치 기초에서 같은 말을 다르게 찾아요

검색 서버가 켜진 상태에서 실행해요. 상품은 1번 노트북 거치대와 2번 마우스예요. 검색어 랩탑을 분석하지 않고 비교하는 term과 동의어를 적용하는 match 중 어떤 쪽이 1번을 찾을까요?

```powershell
./products.ps1
```

처음 두 줄은 같은 랩탑을 물어봐요. term은 0건, match는 노트북 거치대 한 건이에요. 다음 세 줄은 초성 칸의 시작을 비교해요. ㄴㅌㅂ은 노트북 거치대, ㄱㅊㄷ는 0건, ㅁㅇㅅ는 마우스예요. products.ps1 아래쪽의 검색 조건에서 ㄱㅊㄷ만 ㄴㅌ으로 바꿔요. 결과를 다시 보고 원래대로 돌려요. 상품명과 초성을 짝지어 넣는 일은 스프링 실습에서 코드로 처리해요.

## 2. 서버 없이 초성 함수 확인하기

```powershell
mvn test
```

`Initials.extract`가 노트북 거치대를 ㄴㅌㅂㄱㅊㄷ로 바꾸는지 확인해요. 이 단계는 서버가 없어도 돌아가요.

## 3. 주문 실습

```powershell
mvn spring-boot:run "-Dspring-boot.run.profiles=order"
```

출력에서 이 줄들을 찾아보세요.

- `[보냄]` 줄: 보낸 주문, 토픽, 오프셋이 나와요. 보관에 성공했다는 기록이에요.
- `[배송 그룹]`, `[통계 그룹]` 줄: 두 그룹이 각각 받은 주문이에요.
- `[결과]` 줄: 그룹마다 받은 주문 목록이에요.

바꿔 볼 곳은 `src/main/java/com/example/practice/order/` 안에 있어요.

- `OrderDemo.java`의 `producer.send("A")`: 주문 내용을 바꿔 보세요.
- `OrderListeners.java`의 `topics = ...`: 읽을 곳을 다른 이름으로 바꾸면 무엇이 달라지는지 보세요.

> 조심하세요. 보낸 토픽과 리스너의 topics가 다르면 오류 없이 아무것도 받지 못해요. `[보냄]` 줄의 토픽과 비교해 보세요.

## 4. 검색 실습

주문 실습을 했다면 `docker compose down`으로 먼저 정리해요. `docker compose up -d elasticsearch`로 검색 서버를 켜요.

```powershell
mvn spring-boot:run "-Dspring-boot.run.profiles=search"
```

출력에서 이 줄들을 찾아보세요.

- `[저장]` 줄: 저장한 상품의 이름과 초성(initials)이에요.
- `[검색]` 줄: 검색어마다 찾은 상품이에요.
- `[거절]` 줄: 공백뿐인 검색어는 요청을 보내지 않고 막아요.

읽을 파일은 이렇게 나뉘어 있어요.

- `src/main/resources/es/product-settings.json`: 분석기와 동의어 규칙(노트북, 랩탑)이에요.
- `src/main/resources/es/product-mapping.json`: name은 text, initials는 keyword예요.
- `src/main/java/com/example/practice/search/ProductSearch.java`: 일반어는 name에 match, 초성만 있으면 initials에 prefix를 써요.

> 조심하세요. 동의어 규칙을 바꾸면 이미 만든 인덱스에는 반영되지 않아요. 이 실습은 실행마다 새 인덱스를 만들어서 다시 실행하면 돼요.

### 조건 하나씩 바꿔 보기

1. 처음 실행에서 랩탑과 ㄴㅌㅂ이 모두 1번을 찾는지 확인해요. ㄱㅊㄷ는 맨 앞에 없어서 빈 목록이 나와요.
2. product-settings.json의 노트북, 랩탑을 노트북, 노트컴퓨터로 바꿔요. 다시 실행하기 전에 랩탑 결과만 예상해요. 새 실행에서 랩탑이 사라지고 ㄴㅌㅂ은 남는지 봐요. 설정을 되돌려요.
3. SearchDemo.java의 입력 목록에서 ㄴㅌㅂ을 ㄴㅌ으로 바꿔요. 두 자음으로도 같은 상품이 나오나요? ㄱㅊㄷ와 비교하고 원래 입력을 복원해요.
4. ProductSearch.java의 prefix 줄에서 initials를 name으로 바꿔요. 일반어와 초성 중 어느 쪽이 실패할까요? 다시 실행해 두 결과를 대조하고 initials로 되돌려요.

## 5. 서버 끄기

```powershell
docker compose down
```

이 폴더의 compose로 켠 실습 서버만 꺼요. 다른 컨테이너는 건드리지 않아요.
