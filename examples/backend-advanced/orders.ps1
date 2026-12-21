# PowerShell에서 실행해요. 실습용 Kafka 컨테이너 안의 도구만 사용해요.
$ErrorActionPreference = 'Stop'
$topic = 'practice-' + [guid]::NewGuid().ToString('N')
$server = 'localhost:19092'
function Invoke-OrderTool {
    param([string] $Tool)
    docker compose exec -T kafka "/opt/kafka/bin/$Tool.sh" --bootstrap-server $server @args
    if ($LASTEXITCODE -ne 0) { throw "도구 실행 실패 $Tool" }
}

function Send-Order {
    param([string] $Order)
    $Order | docker compose exec -T kafka /opt/kafka/bin/kafka-console-producer.sh --bootstrap-server $server --topic $topic
    if ($LASTEXITCODE -ne 0) { throw '주문 전송 실패' }
}

function Read-Orders {
    param([string] $Team, [int] $Count)
    # 처음 온 팀은 처음부터, 이미 읽은 팀은 저장한 위치부터 읽어요.
    Invoke-OrderTool kafka-console-consumer --topic $topic --group "$topic-$Team" --from-beginning --max-messages $Count --timeout-ms 15000 --property print.offset=true
}

# 이 실행만의 빈 토픽 한 줄을 만들어요.
Invoke-OrderTool kafka-topics --create --topic $topic --partitions 1 --replication-factor 1
try {
    Send-Order A
    Write-Host '배송 팀이 처음 읽은 주문'
    Read-Orders shipping 1

    # 두 번째 주문을 보내기 전에 배송 팀이 A까지 읽었어요.
    Send-Order B
    Write-Host '같은 배송 팀이 다시 시작하면'
    Read-Orders shipping 1
    Write-Host '새 통계 팀이 처음부터 읽으면'
    Read-Orders stats 2
} finally {
    Invoke-OrderTool kafka-topics --delete --topic $topic
}
