# 로컬에서 앱 한 개부터 복구까지

MQ의 쿠버네티스 기초과 함께 열어요. 직접 실행하지 않아도 MQ 안의 기록으로 풀 수 있어요. 아래 명령은 Windows PowerShell 한 창에서 순서대로 실행해요. 각 상자의 한 줄을 입력하고 Enter를 눌러요. 오류가 나오면 다음 단계로 넘어가지 마세요.

## 1. 도구를 하나씩 확인해요

개인용 PC의 [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/)을 설치하고 Linux 컨테이너 모드로 켜요. 자체 Kubernetes는 켜지 않아도 돼요. 시작 메뉴에서 PowerShell을 열어요.

```powershell
echo A
docker context show
docker version
```

A가 보이면 명령을 입력할 수 있어요. 이 안내는 로컬 desktop-linux 환경만 사용해요. 다른 대상이거나 Server 버전이 없으면 멈춰요. 원격 Docker나 회사 클러스터에서는 진행하지 마세요.

[kind 설치 안내](https://kind.sigs.k8s.io/docs/user/quick-start/#installation)의 Windows 항목으로 kind를 설치해요. 이 도구가 Docker 안에 연습장을 만들어요.

```powershell
kind version
```

[kubectl 설치 안내](https://kubernetes.io/docs/tasks/tools/install-kubectl-windows/)를 따라 명령 도구를 설치해요. 설치 뒤에는 새 PowerShell 창을 열어요.

```powershell
kubectl version --client
```

도구 버전이 보이면 준비됐어요. 이 명령은 서버에 접속하지 않아요.

## 2. 전용 클러스터를 만들어요

이름과 설정 파일을 새로 만들어요. 이 창을 닫지 마세요. 평소 쓰는 kubeconfig를 건드리지 않도록 모든 명령에 전용 파일을 지정해요.

```powershell
if ($env:DOCKER_HOST -or (docker context show) -ne 'desktop-linux') { throw '로컬 Docker Desktop을 확인하세요' }
$lab = 'mq-' + [guid]::NewGuid().ToString('N').Substring(0,10)
$cfg = Join-Path $env:TEMP "$lab.yaml"
$ctx = "kind-$lab"
$existing = kind get clusters
if ($LASTEXITCODE -ne 0 -or $lab -in $existing -or (Test-Path -LiteralPath $cfg)) { throw '새 이름이 필요해요' }
$lab
$cfg
kind create cluster --name $lab --kubeconfig $cfg --wait 180s
if ($LASTEXITCODE -ne 0) { throw '생성 실패. 배포하지 마세요' }
```

출력된 이름과 경로를 적어 둬요. 아래 함수는 매번 대상 이름을 확인해요. 함수 전체를 한 번에 붙여 넣어요.

```powershell
function Invoke-MqLab {
    if (!$lab -or !$cfg -or $ctx -ne "kind-$lab") { throw '실습 변수를 확인하세요' }
    $actual = kubectl --kubeconfig $cfg config current-context
    if ($LASTEXITCODE -ne 0 -or $actual -ne $ctx) { throw '실습 대상이 달라요' }
    kubectl --kubeconfig $cfg --context $ctx --namespace default @args
    if ($LASTEXITCODE -ne 0) { throw '출력의 오류를 먼저 확인하세요' }
}
```

```powershell
Invoke-MqLab get nodes
```

이름이 방금 만든 이름으로 시작하고 STATUS가 Ready인지 봐요.

## 3. 웹 앱 한 개를 배포해요

nginx는 웹 페이지를 보여 줘요. web은 이번 배포의 이름이에요. 이미지 다운로드에는 시간이 걸릴 수 있어요.

```powershell
Invoke-MqLab create deployment web --image=nginx:1.28-alpine
Invoke-MqLab rollout status deployment/web --timeout=180s
Invoke-MqLab get deployment web
Invoke-MqLab get pods --show-labels
```

READY 1/1과 app=web을 찾아요. 이미지가 오지 않으면 다음 줄에서 Events를 확인해요.

```powershell
Invoke-MqLab describe pods -l app=web
```

## 4. 내 컴퓨터에서 페이지를 열어요

서비스는 web 앱에 연결하는 이름이에요. 주소가 있는지 먼저 확인해요.

```powershell
Invoke-MqLab expose deployment web --port=80 --target-port=80 --type=ClusterIP
Invoke-MqLab get endpointslices -l kubernetes.io/service-name=web
Invoke-MqLab port-forward --address 127.0.0.1 service/web 18080:80
```

마지막 줄은 연결을 유지하느라 기다려요. 브라우저로 [연습 페이지](http://127.0.0.1:18080)를 열어요. nginx 환영 문구를 찾아요. 개발자 도구의 네트워크 탭에서 새로고침하면 문서 응답 200을 볼 수 있어요. 터미널로 돌아와 Ctrl+C로 연결만 끝내요.

## 5. 세 개로 늘려요

추가할 수와 최종 수 중 무엇을 써야 할지 예상해요.

```powershell
Invoke-MqLab scale deployment/web --replicas=3
Invoke-MqLab rollout status deployment/web --timeout=180s
Invoke-MqLab get deployment web
$before = (Invoke-MqLab get pods -l app=web -o json | ConvertFrom-Json).items
$before.metadata | Select-Object name,uid
```

3/3과 고유 번호 세 개를 확인해요. 각 줄을 종이에 A, B, C로 표시해 봐요.

## 6. 한 개를 지워 복구를 확인해요

배포 목표는 그대로 두고 첫 Pod만 지워요.

```powershell
if ($before.Count -ne 3) { throw '먼저 세 개를 확인하세요' }
$victim = $before[0].metadata.name
Invoke-MqLab delete pod $victim --wait=true
Invoke-MqLab rollout status deployment/web --timeout=180s
Invoke-MqLab get deployment web
$after = (Invoke-MqLab get pods -l app=web -o json | ConvertFrom-Json).items
Compare-Object $before.metadata.uid $after.metadata.uid
```

왼쪽 화살표는 사라진 번호, 오른쪽은 새 번호예요. 각각 하나씩 보이고 READY가 3/3인지 확인해요. 준비 중이라면 조회를 반복해요. 4단계의 port-forward 줄만 다시 실행해 페이지를 확인해요. Ctrl+C로 종료해요.

## 7. 이번 실습만 정리해요

처음 기록한 이름과 같은지 눈으로도 대조해요. 다른 클러스터 이름은 입력하지 마세요.

```powershell
$lab
if ($env:DOCKER_HOST -or (docker context show) -ne 'desktop-linux' -or $lab -notmatch '^mq-[0-9a-f]{10}$' -or $cfg -ne (Join-Path $env:TEMP "$lab.yaml")) { throw '실습 대상을 확인하세요' }
kind delete cluster --name $lab --kubeconfig $cfg
kind get clusters
```

이번 이름만 사라졌는지 확인해요. 처음부터 다시 하려면 새 이름으로 시작해요.
