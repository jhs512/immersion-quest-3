"""실행형 수업의 Docker 환경을 준비하고 확인한다. 표준 라이브러리만 쓴다.

prepare(lab, family, key, work, token): 사용자가 동의한 뒤에만 부른다.
    Docker Desktop을 켜고, 이 실습 전용 서버나 kind 클러스터를 만들거나 다시 쓴다.
require(lab, family, key, step, work, token): 조회만 한다. 아무것도 켜거나 만들지 않는다.
둘 다 환경을 쓸 수 없으면 Unavailable을 던진다.

안전 원칙
- 이 컴퓨터의 Docker Desktop(desktop-linux)만 쓴다. 원격 주소면 켜 보지도 않고 멈춘다.
- 사용자의 현재 Docker 컨텍스트와 기본 kubeconfig는 바꾸지 않는다.
- 서버 설계도는 앱에 든 원본으로 만든다. 학습자의 compose.yaml은 읽지 않는다.
  학습자 파일에서 가져오는 값은 .env의 포트 숫자 하나뿐이다.
- 이미 있는 컨테이너와 볼륨은 지우거나 다시 만들지 않는다.
"""

import contextlib
import json
import os
from pathlib import Path
import re
import signal
import socket
import subprocess
import sys
import tempfile
import time

CONTEXT = "desktop-linux"
# 앱은 실행을 900초에 끊는다. 그 전에 스스로 멈추고 이유를 알려 준다.
BUDGET = 840
STARTUP = 240
# Docker가 필요 없는 스텝과, 환경이 없어도 되는 정리 스텝.
SKIP = {
    "stream": {"build-first", "initials-function", "cleanup"},
    "cluster": {"install-kind", "install-kubectl", "app-cleanup", "cluster-delete"},
}
DROP_ENV = ("DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_TLS", "DOCKER_CERT_PATH", "DOCKER_API_VERSION",
            "DOCKER_DEFAULT_PLATFORM", "COMPOSE_", "KIND_", "KUBECONFIG", "LAB_PORT")


class Unavailable(RuntimeError):
    """실습 환경이 없거나 아직 쓸 수 없는 상태."""


# ---------------------------------------------------------------- 명령 실행

def _search_dirs(work):
    """PATH와 표준 설치 위치. 상대 경로와 실습 폴더 안은 뺀다."""
    dirs = [Path(p.strip('"')) for p in os.environ.get("PATH", "").split(os.pathsep) if p]
    if os.name == "nt":
        for variable, parts in (("ProgramFiles", ("Docker", "Docker", "resources", "bin")),
                                ("LOCALAPPDATA", ("Programs", "DockerDesktop", "resources", "bin")),
                                ("LOCALAPPDATA", ("Microsoft", "WinGet", "Links")),
                                ("ProgramFiles", ("WinGet", "Links"))):
            if os.environ.get(variable):
                dirs.append(Path(os.environ[variable]).joinpath(*parts))
    else:
        dirs += [Path("/opt/homebrew/bin"), Path("/usr/local/bin"),
                 Path("/Applications/Docker.app/Contents/Resources/bin")]
    labs = work.resolve().parent
    safe = []
    for folder in dirs:
        try:
            if folder.is_absolute() and folder.is_dir() and not folder.resolve().is_relative_to(labs):
                safe.append(folder)
        except OSError:
            continue
    return safe


def _kill_tree(process):
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        if os.name == "nt":
            taskkill = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "taskkill.exe"
            subprocess.run([str(taskkill), "/PID", str(process.pid), "/T", "/F"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=20, creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            os.killpg(process.pid, signal.SIGKILL)
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        process.kill()
        process.wait(timeout=20)


class _Shell:
    """신뢰한 실행 파일만 부른다. 임시 폴더 하나와 전체 제한 시간을 함께 관리한다."""

    def __init__(self, work, temporary, budget=BUDGET):
        self.work = work
        self.temporary = Path(temporary)
        self.deadline = time.monotonic() + budget
        self.dirs = _search_dirs(work)

    def left(self):
        return self.deadline - time.monotonic()

    def tool(self, name):
        filename = name + ".exe" if os.name == "nt" else name
        labs = self.work.resolve().parent
        for folder in self.dirs:
            path = folder / filename
            with contextlib.suppress(OSError):
                if (path.is_file() and os.access(path, os.X_OK)
                        and not path.resolve().is_relative_to(labs)):
                    return path
        raise Unavailable(f"{name} 명령을 찾지 못했어요. 설치한 뒤 MQ를 다시 여세요.")

    def environment(self):
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(DROP_ENV) and k.upper() != "PATH"}
        # kind도 안에서 docker를 부른다. 앞에서 확인한 것과 같은 docker를 쓰게 한다.
        env["PATH"] = os.pathsep.join(map(str, [self.tool("docker").parent, *self.dirs]))
        env["DOCKER_CONTEXT"] = CONTEXT
        env["KIND_EXPERIMENTAL_PROVIDER"] = "docker"
        env["KUBECONFIG"] = str(self.temporary / "kubeconfig")
        return env

    def run(self, name, *args, timeout=30.0):
        """(종료 코드, 출력, 오류). 시간이 다 되면 종료 코드는 None이다."""
        options = ({"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt"
                   else {"start_new_session": True})
        executable = self.tool(name)
        # 파이프 대신 파일로 받는다. 손자 프로세스가 남아도 여기서 멈추지 않는다.
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            try:
                process = subprocess.Popen([str(executable), *args], stdin=subprocess.DEVNULL, stdout=out,
                                           stderr=err, cwd=self.temporary, env=self.environment(), **options)
            except OSError as error:
                raise Unavailable(f"{name}을(를) 실행하지 못했어요. 설치를 확인하세요. ({error})") from None
            try:
                code = process.wait(timeout=max(1.0, min(timeout, self.left())))
            except subprocess.TimeoutExpired:
                _kill_tree(process)
                code = None
            out.seek(0)
            err.seek(0)
            return code, out.read().decode("utf-8", "replace"), err.read().decode("utf-8", "replace")

    def docker(self, *args, timeout=30.0):
        return self.run("docker", "--context", CONTEXT, *args, timeout=timeout)

    def query(self, *args):
        code, out, err = self.docker(*args)
        if code != 0:
            raise Unavailable("Docker 상태를 읽지 못했어요. 잠시 뒤 다시 시도하세요. " + _tail(err))
        return out


def _tail(text):
    return text.strip()[-400:]


# ---------------------------------------------------------------- Docker Desktop

def _docker_problem(shell):
    """켜져 있으면 빈 글자, 꺼져 있으면 이유. 켜도 소용없는 상태면 바로 멈춘다."""
    code, out, _ = shell.run("docker", "context", "inspect", CONTEXT, timeout=20)
    if code != 0:
        return "desktop-linux 연결 정보가 아직 없어요."
    try:
        host = json.loads(out)[0]["Endpoints"]["docker"]["Host"]
    except (ValueError, LookupError, TypeError):
        return "desktop-linux 연결 정보를 읽지 못했어요."
    if not isinstance(host, str) or not host.startswith(("npipe:////./pipe/", "unix:///")):
        raise Unavailable("desktop-linux가 원격 Docker를 가리켜요. 이 실습은 내 컴퓨터에서만 해요.")
    code, out, _ = shell.docker("info", "--format", "{{json .}}", timeout=20)
    try:
        info = json.loads(out)
    except ValueError:
        info = None
    if code != 0 or not isinstance(info, dict) or info.get("ServerErrors") or not info.get("ServerVersion"):
        return "Docker Desktop이 꺼져 있어요."
    if "Docker Desktop" not in str(info.get("OperatingSystem")):
        raise Unavailable("desktop-linux가 Docker Desktop이 아니에요. 연결 설정을 되돌리세요.")
    if info.get("OSType") != "linux":
        raise Unavailable("Docker Desktop이 Windows 컨테이너 모드예요. Linux 컨테이너로 바꾸세요.")
    return ""


def _desktop_command():
    """설치된 Docker Desktop을 켜는 명령. 없으면 None."""
    if sys.platform == "darwin":
        for app in (Path("/Applications/Docker.app"), Path.home() / "Applications/Docker.app"):
            if app.is_dir():
                return ["/usr/bin/open", "-g", str(app)]
    elif os.name == "nt":
        for variable, parts in (("ProgramFiles", ("Docker", "Docker")),
                                ("LOCALAPPDATA", ("Programs", "DockerDesktop"))):
            if os.environ.get(variable):
                path = Path(os.environ[variable]).joinpath(*parts, "Docker Desktop.exe")
                if path.is_file():
                    return [str(path)]
    return None


def _launch(command):
    options = {"start_new_session": True}
    if os.name == "nt":
        options = {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP}
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(DROP_ENV)}
    try:
        # MQ의 출력 연결을 물려주지 않는다. 물려주면 MQ가 끝을 알 수 없다.
        subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         cwd=Path(command[0]).parent, env=env, **options)
    except OSError as error:
        raise Unavailable(f"Docker Desktop을 켜지 못했어요. 직접 켠 뒤 다시 준비하세요. ({error})") from None


def _start_docker(shell):
    command = _desktop_command()
    try:
        problem = _docker_problem(shell)
        if not problem:
            return
    except Unavailable:
        # 명령 도구도 앱도 없을 때만 설치 안내로 바꾼다.
        with contextlib.suppress(Unavailable):
            shell.tool("docker")
            command = command or [""]
        if command:
            raise
    if not command:
        raise Unavailable("Docker Desktop을 찾지 못했어요. https://docs.docker.com/desktop/ 에서 설치하세요.")
    _launch(command)
    until = min(shell.deadline, time.monotonic() + STARTUP)
    while time.monotonic() < until:
        time.sleep(3)
        problem = _docker_problem(shell)
        if not problem:
            return
    raise Unavailable("Docker Desktop이 아직 준비되지 않았어요. 앱 창의 안내를 마친 뒤 다시 준비하세요. " + problem)


# ---------------------------------------------------------------- Kafka·Elasticsearch

def _server(shell, lab, key, token):
    """이 실습의 서버 컨테이너 정보. 없으면 None, 남의 것이거나 바뀐 것이면 멈춘다."""
    service = lab.KEYS[key]
    project = lab._project(key, token)
    ids = shell.query("ps", "-aq", "--no-trunc",
                      "--filter", f"label=com.docker.compose.project={project}",
                      "--filter", f"label=com.docker.compose.service={service}").split()
    if not ids:
        return None
    found = json.loads(shell.query("inspect", "--type", "container", *ids))
    if len(found) != 1 or (found[0]["Config"].get("Labels") or {}).get("mq.lab.token") != token \
            or found[0]["Config"].get("Image") != lab.IMAGES[service]:
        raise Unavailable("같은 이름의 다른 서버가 있어요. 지우지 않고 그대로 뒀어요. "
                          f"docker ps -a에서 {project}를 확인하세요.")
    return found[0]


def _server_port(lab, key, info):
    """건강한 서버가 이 컴퓨터에만 연 포트. 아직 쓸 수 없으면 None."""
    state = info["State"]
    if not state.get("Running") or (state.get("Health") or {}).get("Status") != "healthy":
        return None
    bindings = (info["NetworkSettings"].get("Ports") or {}).get(lab.INNER_PORT[lab.KEYS[key]]) or []
    return next((b["HostPort"] for b in bindings if b.get("HostIp") == "127.0.0.1"), None)


def _lab_port(work):
    """학습자의 .env에서 숫자 하나만 꺼낸다."""
    path = work / ".env"
    try:
        text = "" if path.is_symlink() or path.stat().st_size > 10_000 else path.read_text("utf-8-sig")
    except (OSError, UnicodeDecodeError):
        text = ""
    found = re.findall(r"^\s*LAB_PORT\s*=\s*[\"']?([0-9]{4,5})[\"']?\s*$", text, re.MULTILINE)
    if len(found) != 1 or not 1024 <= int(found[0]) <= 65535:
        raise Unavailable(".env에 LAB_PORT=23456처럼 포트 숫자 한 줄만 저장하세요.")
    return int(found[0])


def _compose(lab, key, token, port):
    """앱에 든 원본 설계도에 이름과 포트를 채운다."""
    text = lab.KAFKA_COMPOSE if lab.KEYS[key] == "kafka" else lab.ES_COMPOSE
    text = (text.replace("@PROJECT@", lab._project(key, token)).replace("@TOKEN@", token)
            .replace("${LAB_PORT}", str(port)))
    # Compose가 환경 변수로 바꿔 채울 자리를 남기지 않는다.
    if "$" in text:
        raise RuntimeError("서버 설계도에 채우지 못한 값이 있어요. 앱을 업데이트하세요.")
    return text


def _prepare_stream(shell, lab, key, work, token):
    info = _server(shell, lab, key, token)
    port = info and _server_port(lab, key, info)
    if not port:
        wanted = _lab_port(work)
        if info is None:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
                try:
                    probe.bind(("127.0.0.1", wanted))
                except OSError:
                    raise Unavailable(f"{wanted} 포트를 다른 프로그램이 써요. "
                                      ".env의 LAB_PORT를 다른 숫자로 바꾸세요.") from None
        design = shell.temporary / "compose.yaml"
        design.write_text(_compose(lab, key, token, wanted), encoding="utf-8", newline="\n")
        # --no-recreate: 이미 있는 서버는 설계도가 달라도 그대로 켜기만 한다.
        code, _, err = shell.docker(
            "compose", "--project-name", lab._project(key, token), "--project-directory", str(shell.temporary),
            "--file", str(design), "up", "--detach", "--wait", "--no-recreate", lab.KEYS[key],
            timeout=shell.left())
        if code is None:
            raise Unavailable("서버를 내려받거나 켜는 데 오래 걸려요. 다시 준비하면 이어서 해요.")
        if code:
            raise Unavailable("서버를 켜지 못했어요. 아래 이유를 확인한 뒤 다시 준비하세요.\n" + _tail(err))
        info = _server(shell, lab, key, token)
        port = info and _server_port(lab, key, info)
        if not port:
            raise Unavailable("서버를 켰지만 아직 답하지 않아요. 잠시 뒤 다시 준비하세요.")
    return f"내 서버가 켜져 있어요. 컨테이너 {info['Id'][:12]}, 포트는 {port}예요."


# ---------------------------------------------------------------- kind

def _node(shell, name):
    """이 실습의 노드 컨테이너 정보. 없으면 None."""
    ids = shell.query("ps", "-aq", "--no-trunc", "--filter", f"label=io.x-k8s.kind.cluster={name}").split()
    if not ids:
        return None
    found = json.loads(shell.query("inspect", "--type", "container", *ids))
    if len(found) != 1 or found[0]["Name"].lstrip("/") != f"{name}-control-plane":
        raise Unavailable(f"{name} 클러스터의 노드 구성이 달라요. 지우지 않고 그대로 뒀어요.")
    return found[0]


def _node_ready(shell, info):
    code, out, _ = shell.docker("exec", info["Id"], "kubectl", "--kubeconfig=/etc/kubernetes/admin.conf",
                                "--request-timeout=5s", "get", "--raw", "/readyz", timeout=15)
    return code == 0 and out.strip() == "ok"


def _save_kubeconfig(shell, name, work):
    """접속 정보를 실습 폴더에만 둔다. 내용이 다른 이전 파일은 .old로 옮긴다."""
    code, text, err = shell.run("kind", "get", "kubeconfig", "--name", name)
    if code != 0 or f"kind-{name}" not in text:
        raise Unavailable("클러스터 접속 정보를 읽지 못했어요. 잠시 뒤 다시 준비하세요. " + _tail(err))
    target = work / "kubeconfig.yaml"
    if target.exists():
        if target.read_text("utf-8", "replace").strip() == text.strip():
            return
        os.replace(target, work / "kubeconfig.yaml.old")
    # 열쇠가 든 파일이라 처음부터 나만 읽게 만든다.
    descriptor, temporary = tempfile.mkstemp(prefix=".kubeconfig-", dir=work)
    try:
        with open(descriptor, "w", encoding="utf-8", newline="\n") as out:
            out.write(text)
        os.replace(temporary, target)
    except OSError:
        Path(temporary).unlink(missing_ok=True)
        raise


def _prepare_cluster(shell, work, token):
    name = f"mq-{token}"
    target = work / "kubeconfig.yaml"
    if target.is_symlink() or (target.exists() and not target.is_file()):
        raise Unavailable("kubeconfig.yaml이 보통 파일이 아니에요. 다른 곳으로 옮긴 뒤 다시 준비하세요.")
    shell.tool("kind")
    info = _node(shell, name)
    if info is None:
        # 정리할 시간을 남긴다. 여기서 만들다 만 클러스터만 지운다.
        code, _, err = shell.run("kind", "create", "cluster", "--name", name, "--kubeconfig",
                                 str(shell.temporary / "kubeconfig"), "--wait", "180s",
                                 timeout=shell.left() - 60)
        if code != 0:
            if "already exist" not in err:
                shell.run("kind", "delete", "cluster", "--name", name, "--kubeconfig",
                          str(shell.temporary / "kubeconfig"), timeout=50)
            reason = "시간이 너무 오래 걸렸어요." if code is None else _tail(err)
            raise Unavailable("전용 클러스터를 만들지 못했어요. 이유를 확인한 뒤 다시 준비하세요.\n" + reason)
        info = _node(shell, name)
        if info is None:
            raise Unavailable("만든 클러스터를 찾지 못했어요. 다시 준비하세요.")
    elif not info["State"].get("Running"):
        code, _, err = shell.docker("start", info["Id"], timeout=60)
        if code != 0:
            raise Unavailable("멈춘 노드를 켜지 못했어요. " + _tail(err))
    until = min(shell.deadline, time.monotonic() + 180)
    while not _node_ready(shell, info):
        if time.monotonic() >= until:
            raise Unavailable("클러스터가 아직 답하지 않아요. 잠시 뒤 다시 준비하세요. 계속 같으면 "
                              f"kind delete cluster --name {name} --kubeconfig kubeconfig.yaml을 실행하세요.")
        time.sleep(3)
    _save_kubeconfig(shell, name, work)
    return f"전용 클러스터 {name}가 켜져 있어요. 접속 정보는 kubeconfig.yaml에만 있어요."


# ---------------------------------------------------------------- 공개 함수

@contextlib.contextmanager
def _lock(path):
    """같은 실습을 두 번 동시에 준비하지 않는다. 프로그램이 죽으면 저절로 풀린다."""
    if path.is_symlink():
        raise RuntimeError("연결된 경로는 실습에 사용할 수 없어요.")
    with open(path, "a+b") as handle:
        try:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Unavailable("이 실습을 이미 준비하고 있어요. 끝난 뒤 다시 시도하세요.") from None
        yield  # 파일을 닫으면 잠금도 풀린다.


def _guard(action):
    """도구의 뜻밖의 출력도 환경 문제로 알린다."""
    try:
        with tempfile.TemporaryDirectory(prefix="mq-env-", ignore_cleanup_errors=True) as temporary:
            return action(temporary)
    except (OSError, ValueError, LookupError, TypeError, AttributeError) as error:
        raise Unavailable(f"환경 상태를 읽지 못했어요. 잠시 뒤 다시 시도하세요. "
                          f"({type(error).__name__}: {error})") from error


def prepare(lab, family, key, work, token, cleanup=False):
    """환경을 준비하고 근거 한 줄을 준다. Docker를 안 쓰는 수업이면 빈 글자를 준다."""
    if family not in SKIP:
        return ""

    def action(temporary):
        shell = _Shell(work, temporary)
        _start_docker(shell)
        if cleanup:
            return "정리 단계예요. 지운 서버는 다시 만들지 않아요."
        if family == "stream":
            return _prepare_stream(shell, lab, key, work, token)
        return _prepare_cluster(shell, work, token)

    with _lock(work.parent / (key + ".lock")):
        return _guard(action)


def require(lab, family, key, step, work, token):
    """이 스텝에 필요한 환경이 켜져 있는지 조회만 한다."""
    if family not in SKIP or step in SKIP[family]:
        return

    def action(temporary):
        shell = _Shell(work, temporary, budget=120)
        problem = _docker_problem(shell)
        if problem:
            raise Unavailable(problem)
        if step == "docker-ready":
            return
        if family == "stream":
            info = _server(shell, lab, key, token)
            if not info or not _server_port(lab, key, info):
                raise Unavailable("이 실습의 서버가 없거나 아직 켜지지 않았어요.")
        else:
            info = _node(shell, f"mq-{token}")
            if not info or not info["State"].get("Running") or not _node_ready(shell, info):
                raise Unavailable("이 실습의 전용 클러스터가 없거나 아직 켜지지 않았어요.")

    _guard(action)
