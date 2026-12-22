"""Runs from the application's private temporary directory with Python isolated mode.

Exit codes: 0 done, 1 not passed or failed, 2 environment unavailable
(stderr then starts with "환경 준비 필요").
"""
import importlib.util
import os
from pathlib import Path
import secrets
import sys


root = Path(__file__).resolve().parent
family, key, step, operation, directory = sys.argv[1:]
work = Path(directory)
if sys.version_info < (3, 10):
    sys.exit("Python 3.10 이상을 설치하고 MQ를 다시 켜세요.")
sys.path.insert(0, str(root / family))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


lab = load("mq_checker", root / family / "check.py")
# commerce runs without Docker, so it never loads the environment module.
environment = None if family == "commerce" else load("mq_environment", root / "environment.py")

def tools_ready():
    if key.startswith("spring-"):
        lab._java_ready(work)
    elif key == "kubernetes-lab":
        lab._tool("kubectl", work)
    elif key == "order-payout":
        import re
        import shutil
        import subprocess
        java = shutil.which("javac")
        if not java or Path(java).resolve().is_relative_to(work):
            raise RuntimeError("JDK 25를 설치하고 MQ를 다시 열어요. javac가 필요해요.")
        version = subprocess.run([java, "-version"], capture_output=True, timeout=15,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if not re.search(rb"javac 25\b", version.stdout + version.stderr):
            raise RuntimeError("주문 수업은 JDK 25를 사용해요. PATH와 JAVA_HOME을 확인하세요.")


def run():
    marker = work.parent / (key + ".token")
    if work.resolve() != work.parent.resolve() / key or marker.is_symlink():
        raise RuntimeError("연결된 경로는 실습에 사용할 수 없어요.")
    if not marker.exists():
        if operation != "prepare":
            raise RuntimeError("미수행 · 먼저 실습 폴더를 준비하세요.")
        if work.exists():
            raise RuntimeError("기존 폴더를 덮어쓰지 않아요. 폴더를 백업하고 다른 이름으로 옮겨 주세요.")
        work.mkdir(parents=True, exist_ok=False)
        token = secrets.token_hex(5)
        lab.prepare(key, work, token)
        with marker.open("x", encoding="ascii") as f:
            f.write(token)
    token = marker.read_text("ascii")
    if not work.is_dir() or len(token) != 10 or any(c not in '0123456789abcdef' for c in token):
        raise RuntimeError("실습 경로를 확인해요. 원래 폴더를 복구하세요.")
    if step not in ("cleanup", "cluster-delete"):
        try:
            tools_ready()
        except Exception as error:
            print(f"환경 준비 필요 · {error}", file=sys.stderr)
            sys.exit(2)
    if operation == "prepare":
        # The folder stays usable even when the environment step below fails.
        print(f"실습 폴더 · {work} · 실습 번호 {token}", flush=True)
        if environment:
            print(environment.prepare(lab, family, key, work, token, cleanup=True) if step in ("cleanup", "cluster-delete") else environment.prepare(lab, family, key, work, token))
        return
    if environment:
        environment.require(lab, family, key, step, work, token)
    result = lab.check(key, step, work, token)
    if not isinstance(result, str) or not result.strip():
        raise RuntimeError("검사 증거가 없어요.")
    print(result)

try:
    run()
except Exception as e:
    if environment and isinstance(e, environment.Unavailable):
        print(f"환경 준비 필요 · {e}", file=sys.stderr)
        sys.exit(2)
    print(f"{type(e).__name__} · {e}", file=sys.stderr)
    sys.exit(1)
