"""Trusted MQ terminal adapter. Only called for a learner-initiated Compose listing."""
import json
import os
from pathlib import Path
import subprocess
import sys


def observe(docker, work, destination):
    destination.unlink(missing_ok=True)
    if not Path.cwd().samefile(work):
        raise RuntimeError(f"실습 폴더에서 조회하세요. cd \"{work}\"")
    base = [docker, "--context", "desktop-linux"]
    # Keep the native display. Neither table layout nor Compose's JSON dialect is evidence.
    subprocess.run(base + ["compose", "ps"], check=True)
    service, inner = ("kafka", "19092/tcp") if "kafka" in work.name else ("elasticsearch", "9200/tcp")
    ids = subprocess.check_output(base + ["compose", "ps", "-q", service], timeout=20).decode().split()
    if len(ids) != 1:
        raise RuntimeError("전용 서버 한 개가 실행 중인지 확인하고 환경을 다시 준비하세요.")
    data, = json.loads(subprocess.check_output(base + ["inspect", "--type", "container", ids[0]], timeout=20))
    port, = [int(b["HostPort"]) for b in data["NetworkSettings"]["Ports"][inner] if b["HostIp"] == "127.0.0.1"]
    state = data["State"]
    healthy = state["Running"] and state.get("Health", {}).get("Status") == "healthy"
    receipt = dict(id=data["Id"], started=state["StartedAt"], port=port, healthy=healthy)
    temp = destination.with_suffix(".tmp")
    temp.write_text(json.dumps(receipt), encoding="ascii")
    os.replace(temp, destination)
    print(f"MQ · {service} · 127.0.0.1:{port} · " + ("healthy · 조회 완료" if healthy else "준비 중 · 잠시 뒤 다시 조회하세요."))


if __name__ == "__main__":
    try:
        observe(os.environ["MQ_DOCKER"], Path(os.environ["MQ_WORK"]), Path(__file__).with_name("observed.json"))
    except Exception as exc:
        sys.exit(f"MQ · 조회를 마치지 못했어요. {exc}")
