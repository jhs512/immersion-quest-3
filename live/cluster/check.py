"""kubernetes-lab 실제 실행형 수업의 준비와 판정.

안전 원칙
- 판정은 로컬 Docker Desktop(desktop-linux)의 mq-<token> 노드 컨테이너 안에서만 한다.
  노드에 들어 있는 kubectl과 admin.conf를 쓰므로 사용자의 kubeconfig가 필요 없다.
- 학습자의 kubeconfig.yaml은 글자로만 읽는다. kubectl에 넘기지 않으므로
  exec 플러그인이 들어 있어도 실행되지 않는다.
- 기본 kubeconfig(~/.kube/config)는 읽지도 쓰지도 않는다.
- 판정은 조회만 한다. 자원을 만들거나 고치거나 지우지 않는다.
"""

from __future__ import annotations

import base64
import http.client
import ipaddress
import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

KEY = "kubernetes-lab"
DOCKER_CONTEXT = "desktop-linux"
GOOD_IMAGE = "traefik/whoami:v1.10.1"
BAD_IMAGE = "traefik/whoami:no-such-tag"
STATE_FILE = ".mq-progress.json"


class _NotYet(RuntimeError):
    """잠시 뒤 저절로 풀릴 수 있는 상태."""


POD_YAML = """\
# 앱 한 개를 담는 Pod의 설계도예요.
apiVersion: v1
kind: Pod
metadata:
  name: solo              # Pod의 이름
  labels:
    app: solo             # 이름표
spec:
  terminationGracePeriodSeconds: 2
  containers:
    - name: web
      image: FIX_ME       # 여기를 고쳐요. 실행할 앱 이미지예요.
      ports:
        - containerPort: 80
"""

DEPLOYMENT_YAML = """\
# Pod를 원하는 수만큼 유지하는 Deployment의 설계도예요.
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 0             # 여기를 고쳐요. 유지할 Pod 수예요.
  selector:
    matchLabels:
      app: web            # 이 이름표가 붙은 Pod를 관리해요.
  template:               # 아래는 새 Pod를 찍어 낼 틀이에요.
    metadata:
      labels:
        app: web
    spec:
      terminationGracePeriodSeconds: 2
      containers:
        - name: web
          image: traefik/whoami:v1.10.1
          ports:
            - containerPort: 80
          readinessProbe: # 응답할 수 있을 때만 준비됐다고 표시해요.
            httpGet:
              path: /
              port: 80
            periodSeconds: 2
"""

SERVICE_YAML = """\
# 바뀌는 Pod 앞에 두는 고정된 입구, Service의 설계도예요.
apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  type: ClusterIP
  selector:
    app: wrong            # 이 이름표가 붙은 Pod로 요청을 보내요.
  ports:
    - port: 80            # Service가 받는 포트
      targetPort: 80      # Pod가 듣는 포트
"""


# ---------------------------------------------------------------- 준비

def _names(key: str, work: Path, token: str) -> str:
    if key != KEY:
        raise RuntimeError(f"알 수 없는 수업이에요: {key}")
    if not re.fullmatch(r"[0-9a-f]{10}", token):
        raise RuntimeError("실습 번호가 올바르지 않아요. 수업을 다시 여세요.")
    if not work.is_absolute() or not work.is_dir():
        raise RuntimeError("실습 폴더를 찾지 못했어요. 수업을 다시 여세요.")
    return f"mq-{token}"


def prepare(key: str, work: Path, token: str) -> None:
    """설계도 초안과 이름표 파일만 만든다. 클러스터나 자원은 만들지 않는다."""
    work = Path(work)
    name = _names(key, work, token)
    files = {
        "cluster-name.txt": name + "\n",
        "port.txt": f"{20000 + int(token, 16) % 10000}\n",
        "pod.yaml": POD_YAML,
        "deployment.yaml": DEPLOYMENT_YAML,
        "service.yaml": SERVICE_YAML,
    }
    for filename, text in files.items():
        target = work / filename
        if not target.exists():  # 학습자가 고친 파일은 덮어쓰지 않는다.
            target.write_bytes(text.encode("utf-8"))


# ---------------------------------------------------------------- 신뢰된 명령 실행

def _search_dirs() -> list[Path]:
    """PATH와 표준 설치 위치. 앱을 켠 뒤 설치한 도구도 찾기 위해 둘 다 본다."""
    dirs = [Path(p.strip('"')) for p in os.environ.get("PATH", "").split(os.pathsep) if p]
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA")
        program = os.environ.get("ProgramFiles")
        if local:
            dirs.append(Path(local) / "Microsoft" / "WinGet" / "Links")
        if program:
            dirs.append(Path(program) / "WinGet" / "Links")
            dirs.append(Path(program) / "Docker" / "Docker" / "resources" / "bin")
    else:
        dirs += [Path("/opt/homebrew/bin"), Path("/usr/local/bin"),
                 Path("/Applications/Docker.app/Contents/Resources/bin")]
    return dirs


def _tool(name: str, work: Path) -> Path:
    """실행 파일의 절대 경로. 실습 폴더와 상대 경로에 있는 파일은 쓰지 않는다."""
    filename = name + ".exe" if os.name == "nt" else name
    root = work.resolve()
    for folder in _search_dirs():
        if not folder.is_absolute():
            continue
        candidate = folder / filename
        try:
            if not candidate.is_file() or not os.access(candidate, os.X_OK):
                continue
            if root in candidate.resolve().parents:
                continue
        except OSError:
            continue
        return candidate
    raise RuntimeError(f"{name} 명령을 찾지 못했어요. 설치한 뒤 MQ와 터미널을 다시 여세요.")


def _run(work: Path, tool: str, *args: str, timeout: float = 20) -> str:
    env = {k: v for k, v in os.environ.items()
           if k.upper() not in {"DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_TLS_VERIFY",
                                "DOCKER_CERT_PATH", "KUBECONFIG"}}
    # 버전 확인조차 기본 kubeconfig나 사용자 설정을 읽지 않게 한다.
    env["KUBECONFIG"] = str(work / ".no-kubeconfig")
    env["KUBERC"] = "off"
    executable = _tool(tool, work)
    try:
        done = subprocess.run(
            [str(executable), *args], shell=False, env=env, cwd=executable.parent,
            stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"{tool}이(가) {timeout:g}초 안에 답하지 않았어요. "
                           "Docker Desktop이 멈췄는지 확인한 뒤 다시 확인하세요.") from None
    except OSError as error:
        raise RuntimeError(f"{tool}을(를) 실행하지 못했어요: {error}") from None
    if done.returncode:
        detail = done.stderr.decode("utf-8", "replace").strip()[-400:]
        raise RuntimeError(f"{tool} 조회가 실패했어요. {detail}")
    return done.stdout.decode("utf-8", "replace")


def _docker(work: Path, *args: str, timeout: float = 20) -> str:
    # --context는 DOCKER_HOST보다 우선한다. 다른 Docker로 가지 않는다.
    return _run(work, "docker", "--context", DOCKER_CONTEXT, *args, timeout=timeout)


def _docker_ready(work: Path) -> str:
    """desktop-linux가 이 컴퓨터의 Docker Desktop인지 확인하고 서버 버전을 준다."""
    try:
        context = json.loads(_run(work, "docker", "context", "inspect", DOCKER_CONTEXT))
        host = context[0]["Endpoints"]["docker"]["Host"]
    except (ValueError, LookupError, TypeError):
        raise RuntimeError("desktop-linux 연결 정보를 읽지 못했어요. "
                           "Docker Desktop을 다시 시작하세요.") from None
    if not host.startswith(("npipe:////./pipe/", "unix:///")):
        raise RuntimeError("desktop-linux가 원격 Docker를 가리켜요. 이 실습은 로컬에서만 해요.")
    info = json.loads(_docker(work, "info", "--format", "{{json .}}"))
    if info.get("ServerErrors") or not info.get("ServerVersion"):
        raise RuntimeError("Docker 서버가 꺼져 있어요. Docker Desktop을 켜고 기다리세요.")
    if info.get("OSType") != "linux" or "Docker Desktop" not in info.get("OperatingSystem", ""):
        raise RuntimeError("Docker Desktop의 Linux 컨테이너 모드가 아니에요. 모드를 바꾸세요.")
    return info["ServerVersion"]


# ---------------------------------------------------------------- 실습 클러스터 조회

class _Lab:
    def __init__(self, work: Path, name: str):
        self.work = work
        self.name = name
        self.node = f"{name}-control-plane"
        _docker_ready(work)

    def containers(self) -> list[str]:
        out = _docker(self.work, "ps", "-a", "--no-trunc", "--filter",
                      f"label=io.x-k8s.kind.cluster={self.name}", "--format", "{{.ID}}")
        return out.split()

    def container(self) -> dict:
        if not self.containers():
            raise RuntimeError(f"{self.name} 클러스터가 없어요. "
                               "「전용 클러스터의 노드 확인하기」 스텝의 명령부터 실행하세요.")
        found = json.loads(_docker(self.work, "inspect", "--type", "container", self.node))[0]
        if found["Config"]["Labels"].get("io.x-k8s.kind.cluster") != self.name:
            raise RuntimeError("이 실습에서 만든 노드가 아니에요.")
        if not found["State"]["Running"]:
            raise RuntimeError(f"노드가 꺼져 있어요. docker start {self.node} 뒤에 다시 확인하세요.")
        return found

    def exec(self, *args: str, timeout: float = 20) -> str:
        return _docker(self.work, "exec", self.node, *args, timeout=timeout)

    def get(self, *args: str) -> dict | None:
        out = self.exec("kubectl", "--kubeconfig=/etc/kubernetes/admin.conf",
                        "--request-timeout=10s", "--namespace=default",
                        "get", *args, "--ignore-not-found", "-o", "json")
        return json.loads(out) if out.strip() else None

    def pods(self, app: str) -> list[dict]:
        return (self.get("pods", "-l", f"app={app}") or {}).get("items", [])

    def endpoints(self) -> set[str]:
        slices = (self.get("endpointslices", "-l", "kubernetes.io/service-name=web")
                  or {}).get("items", [])
        return {address for item in slices for endpoint in item.get("endpoints") or []
                if (endpoint.get("conditions") or {}).get("ready") is not False
                for address in endpoint.get("addresses", [])}

    def service_answers(self, count: int = 1) -> list[str]:
        """노드에서 Service 주소로 매번 새로 연결해, 답한 Pod의 이름을 모은다."""
        service = self.get("service", "web")
        if not service:
            raise RuntimeError("web Service가 없어요. mqk apply -f service.yaml을 실행하세요.")
        address = ipaddress.ip_address(service["spec"]["clusterIP"])
        url = f"http://[{address}]/" if address.version == 6 else f"http://{address}/"
        try:
            out = self.exec("curl", "-sS", "--noproxy", "*", "--max-time", "2",
                            "-H", "Connection: close", *([url] * count), timeout=45)
        except RuntimeError as error:
            raise _NotYet(f"Service 주소가 아직 답하지 않아요. {error}") from None
        return re.findall(r"^Hostname: (\S+)", out, re.MULTILINE)


def _uid(item: dict) -> str:
    return item["metadata"]["uid"]


def _name(item: dict) -> str:
    return item["metadata"]["name"]


def _image(item: dict) -> str:
    return item["spec"]["containers"][0]["image"]


def _ready(item: dict) -> bool:
    return not item["metadata"].get("deletionTimestamp") and any(
        c["type"] == "Ready" and c["status"] == "True"
        for c in item.get("status", {}).get("conditions", []))


def _waiting(item: dict) -> str:
    for status in item.get("status", {}).get("containerStatuses", []):
        reason = (status.get("state", {}).get("waiting") or {}).get("reason")
        if reason:
            return reason
    return ""


def _eventually(probe, seconds: float = 20):
    """바뀌는 중인 상태(_NotYet)만 기다린다. 확실한 오답은 바로 알려 준다."""
    deadline = time.monotonic() + seconds
    while True:
        try:
            return probe()
        except _NotYet:
            if time.monotonic() >= deadline:
                raise
        time.sleep(1.5)


# ---------------------------------------------------------------- 이전 상태 기록

def _read_state(work: Path) -> dict:
    try:
        state = json.loads((work / STATE_FILE).read_text("utf-8"))
        return state if isinstance(state, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_state(work: Path, state: dict) -> None:
    temporary = work / (STATE_FILE + ".tmp")
    if temporary.is_symlink():
        raise RuntimeError("연결된 상태 파일은 사용할 수 없어요.")
    temporary.write_text(json.dumps(state, ensure_ascii=False, indent=1), "utf-8")
    temporary.replace(work / STATE_FILE)


def _need(state: dict, field: str, step_title: str):
    if field not in state:
        raise RuntimeError(f"앞 상태의 기록이 없어요. 「{step_title}」 스텝을 먼저 확인받으세요.")
    return state[field]


# ---------------------------------------------------------------- 클러스터가 필요 없는 스텝

def _check_docker(work: Path) -> str:
    return f"로컬 Docker Desktop 서버 {_docker_ready(work)}이 답했어요."


def _check_kind(work: Path) -> str:
    match = re.search(r"\bv\d+\.\d+\.\d+\S*", _run(work, "kind", "version"))
    if not match:
        raise RuntimeError("kind 버전을 읽지 못했어요. kind를 다시 설치하세요.")
    return f"설치된 kind {match[0]}이 실행됐어요."


def _check_kubectl(work: Path) -> str:
    try:
        data = json.loads(_run(work, "kubectl", "version", "--client", "-o", "json"))
        version = data["clientVersion"]["gitVersion"]
    except (ValueError, LookupError, TypeError):
        raise RuntimeError("kubectl 버전을 읽지 못했어요. kubectl을 다시 설치하세요.") from None
    return f"설치된 kubectl {version}이 실행됐어요."


# ---------------------------------------------------------------- 전용 클러스터

def _check_cluster(lab: _Lab, _state: dict) -> str:
    container = lab.container()
    path = lab.work / "kubeconfig.yaml"
    retry = (f"kind export kubeconfig --name {lab.name} --kubeconfig kubeconfig.yaml을 "
             "실습 폴더에서 실행하세요.")
    if path.is_symlink() or not path.is_file():
        raise RuntimeError("실습 폴더에 kubeconfig.yaml이 없어요. " + retry)
    if path.stat().st_size > 1_000_000:
        raise RuntimeError("kubeconfig.yaml이 너무 커요. 파일을 지운 뒤 " + retry)
    text = path.read_text("utf-8", "replace")

    # 글자만 대조한다. 이 파일을 kubectl에 넘기지 않는다.
    if re.search(r"\b(exec|auth-provider|tokenFile|proxy-url)\b[\"']?\s*:", text):
        raise RuntimeError("kubeconfig.yaml에 이 실습과 상관없는 실행 설정이 있어요. "
                           "파일을 지운 뒤 " + retry)

    def values(field: str) -> list[str]:
        return re.findall(rf"^[\s-]*{field}:\s*[\"']?([^\s\"']+)", text, re.MULTILINE)

    binding = container["NetworkSettings"]["Ports"]["6443/tcp"][0]
    authority = base64.b64encode(
        lab.exec("cat", "/etc/kubernetes/pki/ca.crt").encode("utf-8")).decode("ascii")
    if (values("current-context") != [f"kind-{lab.name}"]
            or values("server") != [f"https://127.0.0.1:{binding['HostPort']}"]
            or values("certificate-authority-data") != [authority]):
        raise RuntimeError("kubeconfig.yaml이 이번 클러스터만 가리키지 않아요. "
                           "파일을 지운 뒤 " + retry)

    # 새 클러스터라면 예전 UID 기록은 의미가 없다.
    if _read_state(lab.work).get("cluster") != container["Id"]:
        _write_state(lab.work, {"cluster": container["Id"]})
    return f"노드 컨테이너 {container['Id'][:12]}와 전용 설정 파일이 서로 맞아요."


def _check_node(lab: _Lab, _state: dict) -> str:
    def probe() -> str:
        node = lab.get("node", lab.node)
        if not node or not _ready(node):
            raise _NotYet("노드가 아직 Ready가 아니에요. mqk get nodes를 다시 실행하세요.")
        if node["metadata"].get("labels", {}).get("mq-lesson") != "mine":
            raise RuntimeError("노드에 mq-lesson=mine 이름표가 없어요. label 명령을 실행하세요.")
        return f"Ready인 노드 {_name(node)}에 이름표가 붙었어요."
    return _eventually(probe, 10)


# ---------------------------------------------------------------- 홀로 있는 Pod

def _ready_solo(lab: _Lab) -> dict:
    pod = lab.get("pod", "solo")
    if not pod:
        raise RuntimeError("solo Pod가 없어요. mqk apply -f pod.yaml을 실행하세요.")
    if _image(pod) != GOOD_IMAGE:
        raise RuntimeError(f"이미지가 {_image(pod)}예요. pod.yaml을 고쳐 저장한 뒤 다시 적용하세요.")
    if not _ready(pod):
        raise _NotYet(f"solo Pod가 아직 준비되지 않았어요. 상태는 {_waiting(pod) or '준비 중'}이에요.")
    return pod


def _check_pod_create(lab: _Lab, state: dict) -> str:
    pod = _eventually(lambda: _ready_solo(lab))
    state["solo"] = _uid(pod)
    return f"solo Pod가 실행 중이에요. UID는 {_uid(pod)}예요."


def _check_pod_delete(lab: _Lab, state: dict) -> str:
    before = _need(state, "solo", "Pod 하나를 직접 만들기")

    def probe() -> None:
        if lab.get("pod", "solo"):
            raise RuntimeError("solo Pod가 아직 있어요. mqk delete pod solo를 실행하세요.")
    _eventually(probe, 10)
    return f"UID {before}인 Pod가 사라졌고, 대신 생긴 Pod도 없어요."


def _check_pod_recreate(lab: _Lab, state: dict) -> str:
    before = _need(state, "solo", "Pod 하나를 직접 만들기")
    pod = _eventually(lambda: _ready_solo(lab))
    if _uid(pod) == before:
        raise RuntimeError("처음 만든 Pod가 그대로예요. 지운 뒤 다시 적용하세요.")
    return f"이름은 solo로 같지만 UID가 {before}에서 {_uid(pod)}로 바뀌었어요."


# ---------------------------------------------------------------- Deployment와 Service

def _deployment(lab: _Lab, replicas: int, image: str = GOOD_IMAGE) -> dict:
    """실제 목표와 마지막으로 적용한 파일이 모두 기대와 같은지 확인한다."""
    found = lab.get("deployment", "web")
    if not found:
        raise RuntimeError("web Deployment가 없어요. mqk apply -f deployment.yaml을 실행하세요.")
    applied = found["metadata"].get("annotations", {}).get(
        "kubectl.kubernetes.io/last-applied-configuration")
    if not applied:
        raise RuntimeError("파일로 적용한 기록이 없어요. mqk apply -f deployment.yaml을 실행하세요.")
    for spec, where in ((found["spec"], "클러스터"), (json.loads(applied)["spec"], "적용한 파일")):
        if spec.get("replicas") != replicas:
            raise RuntimeError(f"{where}의 replicas가 {spec.get('replicas')}이에요. "
                               f"deployment.yaml을 {replicas}로 저장하고 적용하세요.")
        actual = _image(spec["template"])
        if actual != image:
            raise RuntimeError(f"{where}의 이미지가 {actual}예요. "
                               f"deployment.yaml의 image를 {image}로 저장하고 적용하세요.")
    return found


def _web_pods(lab: _Lab, count: int) -> list[dict]:
    pods = lab.pods("web")
    ready = [p for p in pods if _ready(p)]
    if len(ready) != count or len(pods) != count:
        raise _NotYet(f"web Pod가 {len(pods)}개이고 {len(ready)}개가 준비됐어요. "
                      f"준비된 Pod {count}개만 남아야 해요. mqk get pods로 보세요.")
    for pod in ready:
        owners = pod["metadata"].get("ownerReferences", [])
        if not any(o["kind"] == "ReplicaSet" for o in owners):
            raise RuntimeError(f"{_name(pod)}는 Deployment가 만든 Pod가 아니에요. 지우고 다시 확인하세요.")
    return ready


def _check_deploy(lab: _Lab, state: dict) -> str:
    def probe():
        if lab.get("pod", "solo"):
            raise RuntimeError("solo Pod가 남아 있어요. mqk delete pod solo를 실행하세요.")
        return _deployment(lab, 1), _web_pods(lab, 1)
    deployment, pods = _eventually(probe)
    state["deployment"] = _uid(deployment)
    state["first"] = _uid(pods[0])
    return f"Deployment가 {_name(pods[0])}를 만들었어요. UID는 {_uid(pods[0])}예요."


def _same_deployment(lab: _Lab, state: dict, found: dict) -> None:
    if _need(state, "deployment", "Deployment로 Pod 맡기기") != _uid(found):
        raise RuntimeError("Deployment를 지웠다가 새로 만들었어요. "
                           "「Deployment로 Pod 맡기기」부터 다시 확인받으세요.")


def _check_self_heal(lab: _Lab, state: dict) -> str:
    before = _need(state, "first", "Deployment로 Pod 맡기기")

    def probe() -> dict:
        _same_deployment(lab, state, _deployment(lab, 1))
        pod = _web_pods(lab, 1)[0]
        if _uid(pod) == before:
            raise RuntimeError("처음 Pod가 그대로예요. mqk delete pod -l app=web을 실행하세요.")
        return pod
    pod = _eventually(probe)
    return f"지운 UID {before} 대신 {_uid(pod)}인 Pod가 저절로 생겼어요."


def _check_service_empty(lab: _Lab, state: dict) -> str:
    def probe() -> dict:
        _web_pods(lab, 1)
        service = lab.get("service", "web")
        if not service:
            raise RuntimeError("web Service가 없어요. mqk apply -f service.yaml을 실행하세요.")
        if service["spec"].get("selector") != {"app": "wrong"}:
            raise RuntimeError("이 스텝은 selector가 app: wrong일 때를 관찰해요. "
                               "service.yaml을 그 값으로 저장하고 적용하세요.")
        if lab.endpoints():
            raise _NotYet("아직 연결된 주소가 남아 있어요. 잠시 뒤 다시 확인하세요.")
        return service
    service = _eventually(probe)
    state["service"] = _uid(service)
    return "Pod는 준비됐지만 Service에 연결된 주소는 0개예요."


def _check_service_fix(lab: _Lab, state: dict) -> str:
    before = _need(state, "service", "이름표가 틀린 Service 관찰하기")

    def probe():
        service = lab.get("service", "web")
        if not service:
            raise RuntimeError("web Service가 없어요. mqk apply -f service.yaml을 실행하세요.")
        if _uid(service) != before:
            raise RuntimeError("Service를 새로 만들었어요. 틀린 이름표 관찰부터 다시 확인받으세요.")
        if service["spec"].get("selector") != {"app": "web"}:
            raise RuntimeError("selector가 아직 app: web이 아니에요. service.yaml을 저장하고 적용하세요.")
        address = _web_pods(lab, 1)[0]["status"]["podIP"]
        if lab.endpoints() != {address}:
            raise _NotYet("Service에 Pod 주소가 아직 연결되지 않았어요.")
        if not lab.service_answers():
            raise _NotYet("Service 주소가 아직 답하지 않아요.")
        return address
    return f"0개였던 연결 주소에 Pod의 {_eventually(probe)}이 들어왔고, 응답도 왔어요."


# ---------------------------------------------------------------- 내 컴퓨터에서 접속

def _port(work: Path) -> int:
    try:
        port = int((work / "port.txt").read_text("utf-8-sig").strip())
    except (OSError, ValueError):
        raise RuntimeError("port.txt에 숫자 하나만 저장하세요.") from None
    if not 1024 <= port <= 65535:
        raise RuntimeError("port.txt에는 1024부터 65535 사이의 숫자를 쓰세요.")
    return port


def _http_pod(lab: _Lab) -> str:
    """port-forward로 실제 요청을 보내고, 답한 Pod가 지금 있는 Pod인지 대조한다."""
    port = _port(lab.work)
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("GET", "/")
        response = connection.getresponse()
        body = response.read(65536).decode("utf-8", "replace")
    except (OSError, http.client.HTTPException):
        raise _NotYet(f"127.0.0.1:{port}에서 답이 없어요. "
                      "port-forward를 켠 터미널이 열려 있는지 보세요.") from None
    finally:
        connection.close()
    match = re.search(r"^Hostname: (\S+)", body, re.MULTILINE)
    names = {_name(p) for p in lab.pods("web") if _ready(p)}
    if response.status != 200 or not match or match[1] not in names:
        raise RuntimeError(f"{port} 포트의 답이 지금 실행 중인 web Pod에서 온 게 아니에요. "
                           "다른 프로그램이 쓰는 포트라면 port.txt의 숫자를 바꾸세요.")
    return match[1]


def _check_http(lab: _Lab, _state: dict) -> str:
    pod = _eventually(lambda: _http_pod(lab), 6)
    return f"HTTP 200이 왔어요. 답한 Pod는 실제로 실행 중인 {pod}예요."


# ---------------------------------------------------------------- 확장, 장애, 복구

def _check_scale(lab: _Lab, state: dict) -> str:
    def probe():
        _same_deployment(lab, state, _deployment(lab, 3))
        pods = _web_pods(lab, 3)
        if lab.endpoints() != {p["status"]["podIP"] for p in pods}:
            raise _NotYet("Service에 Pod 세 개의 주소가 아직 다 연결되지 않았어요.")
        answered = set(lab.service_answers(18)) & {_name(p) for p in pods}
        if len(answered) < 2:
            raise _NotYet("Service 요청이 아직 여러 Pod로 나뉘지 않아요.")
        return pods, answered
    pods, answered = _eventually(probe, 30)
    state["scaled"] = [_uid(p) for p in pods]
    return f"준비된 Pod가 3개예요. Service로 18번 요청하니 {len(answered)}개 Pod가 나눠 답했어요."


def _check_pod_failure(lab: _Lab, state: dict) -> str:
    before = set(_need(state, "scaled", "Pod를 세 개로 늘리기"))

    def probe() -> set[str]:
        _same_deployment(lab, state, _deployment(lab, 3))
        now = {_uid(p) for p in _web_pods(lab, 3)}
        if now == before:
            raise RuntimeError("처음 세 Pod가 그대로예요. 그중 하나를 이름으로 지우세요.")
        return now
    now = _eventually(probe)
    if not before & now:
        # 전부 지웠다면 지금 상태를 새 기준으로 삼아 다시 해 볼 수 있게 한다.
        state["scaled"] = sorted(now)
        _write_state(lab.work, state)
        raise RuntimeError("세 Pod가 모두 바뀌었어요. 지금 세 개를 새 기준으로 기록했어요. "
                           "이번에는 하나만 지우고 다시 확인하세요.")
    return (f"UID {len(before - now)}개가 사라지고 {len(now - before)}개가 새로 생겼어요. "
            f"나머지 {len(before & now)}개는 그대로예요.")


def _check_bad_rollout(lab: _Lab, state: dict) -> str:
    def probe():
        _same_deployment(lab, state, _deployment(lab, 3, BAD_IMAGE))
        pods = lab.pods("web")
        broken = [p for p in pods if _image(p) == BAD_IMAGE
                  and _waiting(p) in {"ErrImagePull", "ImagePullBackOff"}]
        healthy = [p for p in pods if _image(p) == GOOD_IMAGE and _ready(p)]
        if not broken:
            raise _NotYet("새 Pod의 이미지 오류가 아직 보이지 않아요. mqk get pods로 보세요.")
        if len(healthy) != 3:
            raise _NotYet(f"준비된 이전 Pod가 {len(healthy)}개예요. 세 개일 때 다시 확인하세요.")
        if not set(lab.service_answers(3)) & {_name(p) for p in healthy}:
            raise _NotYet("이전 Pod가 Service 요청에 답하지 않아요.")
        return broken, healthy
    broken, healthy = _eventually(probe, 40)
    state["broken"] = [_uid(p) for p in broken]
    return (f"새 Pod는 {_waiting(broken[0])}로 멈췄어요. "
            f"이전 Pod {len(healthy)}개는 계속 요청에 답해요.")


def _check_rollback(lab: _Lab, state: dict) -> str:
    broken = set(_need(state, "broken", "잘못된 이미지 배포하기"))

    def probe():
        _same_deployment(lab, state, _deployment(lab, 3))
        pods = _web_pods(lab, 3)
        if broken & {_uid(p) for p in pods} or any(_image(p) != GOOD_IMAGE for p in pods):
            raise _NotYet("고장 난 Pod가 아직 남아 있어요. rollout status로 기다리세요.")
        return _http_pod(lab)
    pod = _eventually(probe)
    return f"고장 난 Pod가 사라지고 3개가 준비됐어요. {pod}가 HTTP 200으로 답했어요."


# ---------------------------------------------------------------- 정리

def _check_app_cleanup(lab: _Lab, state: dict) -> str:
    _need(state, "deployment", "Deployment로 Pod 맡기기")

    def probe() -> None:
        left = [label for label, found in (
            ("web Deployment", lab.get("deployment", "web")),
            ("web Service", lab.get("service", "web")),
            ("web Pod", lab.pods("web")),
            ("solo Pod", lab.get("pod", "solo"))) if found]
        if left:
            message = f"아직 남아 있어요: {', '.join(left)}. 정리 명령을 다시 실행하세요."
            # Pod만 남았다면 Deployment를 지운 뒤 정리되는 중일 수 있다.
            raise (_NotYet if left == ["web Pod"] else RuntimeError)(message)
    _eventually(probe)
    port = _port(lab.work)
    try:
        socket.create_connection(("127.0.0.1", port), timeout=3).close()
    except OSError:
        return f"앱 자원이 모두 사라졌고 {port} 포트 연결도 닫혔어요."
    raise RuntimeError(f"{port} 포트가 아직 열려 있어요. port-forward 터미널에서 Ctrl+C를 누르세요.")


def _check_cluster_delete(lab: _Lab) -> str:
    state = _read_state(lab.work)
    before = _need(state, "cluster", "전용 클러스터의 노드 확인하기")
    if lab.containers():
        raise RuntimeError(f"{lab.name} 노드가 아직 있어요. kind delete cluster 명령을 실행하세요.")
    path = lab.work / "kubeconfig.yaml"
    if path.is_file() and f"kind-{lab.name}" in path.read_text("utf-8", "replace"):
        raise RuntimeError("설정 파일에 접속 정보가 남았어요. --kubeconfig kubeconfig.yaml을 붙여 "
                           "kind delete cluster 명령을 다시 실행하세요.")
    return f"노드 컨테이너 {before[:12]}와 접속 정보가 사라졌어요. 다른 클러스터는 건드리지 않았어요."


LOCAL_CHECKS = {
    "docker-ready": _check_docker,
    "install-kind": _check_kind,
    "install-kubectl": _check_kubectl,
}
CLUSTER_CHECKS = {
    "cluster-create": _check_cluster,
    "node-label": _check_node,
    "pod-create": _check_pod_create,
    "pod-delete": _check_pod_delete,
    "pod-recreate": _check_pod_recreate,
    "deploy-create": _check_deploy,
    "self-heal": _check_self_heal,
    "service-empty": _check_service_empty,
    "service-fix": _check_service_fix,
    "http-open": _check_http,
    "scale-out": _check_scale,
    "pod-failure": _check_pod_failure,
    "bad-rollout": _check_bad_rollout,
    "rollback": _check_rollback,
    "app-cleanup": _check_app_cleanup,
}
STEP_IDS = [*LOCAL_CHECKS, *CLUSTER_CHECKS, "cluster-delete"]


def _snapshot(work, filename):
    path = work / filename
    try:
        if path.is_symlink() or path.stat().st_size > 4000000:
            raise ValueError
        return json.loads(path.read_bytes())
    except (ValueError, OSError):
        raise RuntimeError(f"{filename} 조사 기록이 없거나 손상됐어요. 안내의 조회 명령을 다시 실행하세요.") from None


def check(key: str, step: str, work: Path, token: str) -> str:
    """실제 상태가 맞으면 관찰 증거를 돌려주고, 아니면 RuntimeError로 안내한다."""
    work = Path(work)
    name = _names(key, work, token)
    if step not in STEP_IDS:
        raise RuntimeError(f"알 수 없는 스텝이에요: {step}")
    try:
        if step in LOCAL_CHECKS:
            evidence = LOCAL_CHECKS[step](work)
            if step == "docker-ready":
                report = _snapshot(work, "engine.json")
                valid = report["Version"] == _docker_ready(work) and report["Os"] == "linux"
            elif step == "install-kind":
                report = _snapshot(work, "control.json")[0]
                valid = report["Id"] == _Lab(work, name).container()["Id"] and report["State"]["Running"]
            else:
                report = _snapshot(work, "client.json")
                valid = report["clientVersion"]["gitVersion"] == json.loads(_run(work, "kubectl", "version", "--client", "-o", "json"))["clientVersion"]["gitVersion"]
            if not valid:
                raise RuntimeError("조사한 대상과 실습 환경이 달라요. MQ 터미널에서 다시 조회하세요.")
            return evidence
        lab = _Lab(work, name)
        if step == "cluster-delete":
            return _check_cluster_delete(lab)
        container = lab.container()
        if step == "cluster-create":
            evidence = _check_cluster(lab, {})
            items = _snapshot(work, "nodes.json")["items"]
            if len(items) != 1 or not _ready(items[0]) or _uid(items[0]) != _uid(lab.get("node", lab.node)):
                raise RuntimeError("내 노드가 Ready일 때 다시 조회하세요.")
            return evidence
        state = _read_state(work)
        if _need(state, "cluster", "전용 클러스터의 노드 확인하기") != container["Id"]:
            raise RuntimeError("클러스터를 새로 만들었어요. "
                               "「전용 클러스터의 노드 확인하기」부터 차례로 다시 확인받으세요.")
        evidence = CLUSTER_CHECKS[step](lab, state)
        _write_state(work, state)
        return evidence
    except (OSError, ValueError, LookupError, TypeError, AttributeError) as error:
        raise RuntimeError("실습 상태를 읽지 못했어요. 잠시 뒤 다시 확인하세요. "
                           f"({type(error).__name__}: {error})") from error


if __name__ == "__main__":
    sys.exit("MQ가 불러 쓰는 파일이에요. 전체 검증은 prove.py로 실행하세요.")
