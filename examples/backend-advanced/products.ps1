# 이 폴더의 검색 서버에서만 실습해요.
$ErrorActionPreference = 'Stop'
$port = docker compose port elasticsearch 9200
if ($LASTEXITCODE -ne 0 -or $port -ne '127.0.0.1:19200') { throw '실습용 검색 서버를 먼저 켜세요.' }
$index = 'practice-' + [guid]::NewGuid().ToString('N')
$address = "http://127.0.0.1:19200/$index"

function Invoke-ProductRequest {
    param([string] $Method, [string] $Path, $Data)
    $json = ConvertTo-Json -InputObject $Data -Depth 20 -Compress
    Invoke-RestMethod -Method $Method -Uri "$address$Path" -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($json))
}

# 분석기와 필드 종류는 스프링 실습과 같은 자료를 써요.
$settings = Get-Content "$PSScriptRoot/src/main/resources/es/product-settings.json" -Raw -Encoding utf8 | ConvertFrom-Json
$mapping = Get-Content "$PSScriptRoot/src/main/resources/es/product-mapping.json" -Raw -Encoding utf8 | ConvertFrom-Json
$created = Invoke-ProductRequest PUT '' @{ settings=$settings; mappings=$mapping }
if (!$created.acknowledged) { throw '새 실습 인덱스를 만들지 못했어요.' }
try {
    # 이름과 초성은 직접 짝지어 넣어요. 다음 수업에서 이 작업을 자동화해요.
    $null = Invoke-ProductRequest PUT '/_doc/1' @{ name='노트북 거치대'; initials='ㄴㅌㅂㄱㅊㄷ' }
    $null = Invoke-ProductRequest PUT '/_doc/2' @{ name='마우스'; initials='ㅁㅇㅅ' }
    $null = Invoke-RestMethod -Method Post -Uri "$address/_refresh"

    # 같은 검색어를 그대로 비교할 때와 분석할 때를 대조해요.
    $queries = @(
        @{ term = @{ name='랩탑' } }
        @{ match = @{ name='랩탑' } }
        @{ prefix = @{ initials='ㄴㅌㅂ' } }
        @{ prefix = @{ initials='ㄱㅊㄷ' } }
        @{ prefix = @{ initials='ㅁㅇㅅ' } }
    )
    foreach ($query in $queries) {
        $result = Invoke-ProductRequest POST '/_search' @{ query=$query }
        $names = @($result.hits.hits | ForEach-Object { $_._source.name })
        Write-Output "$(ConvertTo-Json $query -Compress) -> $($names.Count)건 $($names -join ', ')"
    }
} finally {
    # 이 실행에서 새로 만든 인덱스 하나만 지워요.
    $null = Invoke-RestMethod -Method Delete -Uri $address
}
