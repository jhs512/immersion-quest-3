"""Runs from the application's private temporary directory with Python isolated mode."""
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
spec = importlib.util.spec_from_file_location("mq_checker", root / family / "check.py")
lab = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = lab
spec.loader.exec_module(lab)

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
    if operation == "prepare":
        print(f"준비됨 · {work} · 실습 번호 {token}")
        return
    result = lab.check(key, step, work, token)
    if not isinstance(result, str) or not result.strip():
        raise RuntimeError("검사 증거가 없어요.")
    print(result)

try:
    run()
except Exception as e:
    print(f"{type(e).__name__} · {e}", file=sys.stderr)
    sys.exit(1)
