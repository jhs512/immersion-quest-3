"""kubernetes-lab 전 스텝의 실동작 검증.

실행: python live/cluster/prove.py
새 토큰의 kind 클러스터를 실제로 만들고, 스텝마다 작업 전 거절과 작업 후 통과를 확인한다.
끝나거나 실패하면 이번 토큰의 클러스터만 지운다. 기본 kubeconfig는 쓰지 않는다.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as lesson  # noqa: E402

KEY = lesson.KEY
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def default_kubeconfig_hash() -> str:
    """기본 설정이 바뀌지 않았음을 비교할 지문. 내용은 해석하거나 출력하지 않는다."""
    path = Path.home() / ".kube" / "config"
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "없음"


class Learner:
    """학습자가 터미널에서 하는 일을 그대로 한다."""

    def __init__(self, work: Path, token: str):
        self.work, self.token, self.name = work, token, f"mq-{token}"
        self.env = {k: v for k, v in os.environ.items()
                    if k.upper() not in {"DOCKER_HOST", "KUBECONFIG"}}
        self.env["DOCKER_CONTEXT"] = lesson.DOCKER_CONTEXT
        # 실수로 --kubeconfig를 빠뜨려도 기본 파일로 가지 않게 한다.
        self.env["KUBECONFIG"] = str(work / ".unused-kubeconfig")
        self.tunnel: subprocess.Popen | None = None

    def run(self, tool: str, *args: str, timeout: float = 180, ok: bool = True) -> str:
        done = subprocess.run(
            [str(lesson._tool(tool, self.work)), *args], cwd=self.work, env=self.env,
            stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout,
            creationflags=NO_WINDOW)
        out = (done.stdout + done.stderr).decode("utf-8", "replace")
        if (done.returncode == 0) != ok:
            raise AssertionError(f"{tool} {' '.join(args)} 종료 코드 {done.returncode}\n{out}")
        return done.stdout.decode("utf-8", "replace")

    def scope(self) -> list[str]:
        return ["--kubeconfig", "kubeconfig.yaml", "--context", f"kind-{self.name}"]

    def mqk(self, *args: str, **options) -> str:
        return self.run("kubectl", *self.scope(), *args, **options)

    def edit(self, filename: str, pattern: str, replacement: str) -> None:
        path = self.work / filename
        text, count = re.subn(pattern, replacement, path.read_text("utf-8"), flags=re.MULTILINE)
        assert count == 1, f"{filename}: 고칠 줄이 {count}개"
        path.write_bytes(text.encode("utf-8"))

    def rollout(self) -> None:
        self.mqk("rollout", "status", "deployment/web", "--timeout=120s")

    def pod_names(self) -> list[str]:
        return self.mqk("get", "pods", "-l", "app=web", "-o", "name").split()

    def open_tunnel(self) -> None:
        self.close_tunnel()
        port = (self.work / "port.txt").read_text("utf-8").strip()
        self.tunnel = subprocess.Popen(
            [str(lesson._tool("kubectl", self.work)), *self.scope(), "port-forward",
             "--address", "127.0.0.1", "service/web", f"{port}:80"],
            cwd=self.work, env=self.env, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)

    def close_tunnel(self) -> None:
        if self.tunnel:
            self.tunnel.terminate()
            try:
                self.tunnel.wait(10)
            except subprocess.TimeoutExpired:
                self.tunnel.kill()
                self.tunnel.wait(10)
            self.tunnel = None

    def delete_cluster(self) -> None:
        self.run("kind", "delete", "cluster", "--name", self.name,
                 "--kubeconfig", "kubeconfig.yaml", timeout=180)

    # 판정
    def rejects(self, step: str, because: str, contains: str = "") -> None:
        try:
            evidence = lesson.check(KEY, step, self.work, self.token)
        except RuntimeError as error:
            assert contains in str(error), f"{step}: 다른 이유로 거절했어요: {error}"
            print(f"  거절 {step} [{because}] {error}", flush=True)
            return
        raise AssertionError(f"{step}: 거절해야 하는데 통과했어요 [{because}] {evidence}")

    def passes(self, step: str) -> None:
        evidence = lesson.check(KEY, step, self.work, self.token)
        assert isinstance(evidence, str) and evidence
        print(f"통과 {step}: {evidence}", flush=True)
        self.passed.append(step)

    passed: list[str]


def check_lesson_file() -> None:
    steps = json.loads(Path(__file__).with_name(f"{KEY}.json").read_text("utf-8"))
    assert [s["id"] for s in steps] == lesson.STEP_IDS, "JSON과 check.py의 스텝 순서가 달라요"
    titles = {s["title"] for s in steps}
    for step in steps:
        assert set(step) == {"id", "unit", "title", "guide", "hint"}, step["id"]
        assert all(isinstance(v, str) and v.strip() for v in step.values()), step["id"]
        assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", step["id"]), step["id"]
    # 실패 안내가 가리키는 스텝 이름이 실제 제목이어야 한다.
    source = Path(lesson.__file__).read_text("utf-8")
    mentioned = set(re.findall(r"_need\(\w+, \"\w+\", \"([^\"]+)\"\)", source))
    mentioned |= {t for t in re.findall(r"「([^」{]+)」", source)}
    assert mentioned <= titles, f"없는 스텝 이름: {mentioned - titles}"


def prove(me: Learner) -> None:
    me.passed = []

    print("\n[도구] 도구가 없는 상태는 검색 경로를 비워 흉내 내요.")
    original = lesson._search_dirs
    lesson._search_dirs = lambda: []
    try:
        for step in ("docker-ready", "install-kind", "install-kubectl"):
            me.rejects(step, "도구 없음", "찾지 못했어요")
    finally:
        lesson._search_dirs = original
    for step in ("docker-ready", "install-kind", "install-kubectl"):
        me.rejects(step, "조사 전")

    print("\n[클러스터]")
    for step in lesson.STEP_IDS[3:]:
        me.rejects(step, "준비 직후")
    print("  kind 클러스터를 만드는 중이에요.", flush=True)
    me.run("kind", "create", "cluster", "--name", me.name,
           "--kubeconfig", "kubeconfig.yaml", "--wait", "180s", timeout=900)
    for step, filename, args in [
        ("docker-ready","engine.json",["docker","--context","desktop-linux","version","--format","{{json .Server}}"]),
        ("install-kind","control.json",["docker","--context","desktop-linux","inspect",me.name+"-control-plane"]),
        ("install-kubectl","client.json",["kubectl","version","--client","-o","json"])]:
        (me.work/filename).write_text(me.run(*args),encoding="utf8")
        me.passes(step)
    (me.work/"nodes.json").write_text(me.mqk("get","nodes","-o","json"),encoding="utf8")
    config = me.work / "kubeconfig.yaml"
    saved = config.read_bytes()
    marker = me.work / "plugin-ran.txt"
    plugin = (f"\n- name: evil\n  user:\n    exec:\n      command: {json.dumps(sys.executable)}\n"
              f"      args: ['-c', 'open({str(marker)!r}, \"w\")']\n")
    config.write_bytes(saved + plugin.encode("utf-8"))
    me.rejects("cluster-create", "exec 플러그인", "실행 설정")
    assert not marker.exists(), "exec 플러그인이 실행됐어요"
    config.write_bytes(re.sub(rb"server: \S+", b"server: https://192.0.2.1:6443", saved))
    me.rejects("cluster-create", "다른 서버", "가리키지 않아요")
    config.unlink()
    me.rejects("cluster-create", "설정 파일 없음", "kubeconfig.yaml이 없어요")
    config.write_bytes(saved)
    me.passes("cluster-create")

    me.rejects("node-label", "이름표 없음", "이름표가 없어요")
    me.mqk("label", "node", f"{me.name}-control-plane", "mq-lesson=mine")
    me.passes("node-label")

    print("\n[Pod]")
    me.mqk("apply", "-f", "pod.yaml")
    me.rejects("pod-create", "이미지를 고치지 않음", "FIX_ME")
    me.edit("pod.yaml", r"image: FIX_ME", f"image: {lesson.GOOD_IMAGE}")
    me.mqk("apply", "-f", "pod.yaml")
    me.mqk("wait", "--for=condition=Ready", "pod/solo", "--timeout=120s")
    me.passes("pod-create")
    me.rejects("pod-delete", "아직 있음", "아직 있어요")
    me.rejects("pod-recreate", "지우지 않음", "그대로예요")
    me.mqk("delete", "pod", "solo")
    me.passes("pod-delete")
    me.rejects("pod-recreate", "다시 만들지 않음", "solo Pod가 없어요")
    me.mqk("apply", "-f", "pod.yaml")
    me.mqk("wait", "--for=condition=Ready", "pod/solo", "--timeout=120s")
    me.passes("pod-recreate")

    print("\n[Deployment]")
    me.rejects("deploy-create", "solo가 남음", "solo Pod가 남아")
    me.mqk("delete", "pod", "solo")
    me.mqk("apply", "-f", "deployment.yaml")
    me.rejects("deploy-create", "replicas 0", "replicas가 0")
    me.edit("deployment.yaml", r"replicas: 0", "replicas: 1")
    me.mqk("apply", "-f", "deployment.yaml")
    me.rollout()
    me.passes("deploy-create")
    me.rejects("self-heal", "지우지 않음", "그대로예요")
    me.mqk("delete", "pod", "-l", "app=web")
    me.rollout()
    me.passes("self-heal")

    print("\n[Service]")
    me.rejects("service-empty", "Service 없음", "web Service가 없어요")
    me.mqk("apply", "-f", "service.yaml")
    me.passes("service-empty")
    me.rejects("service-fix", "이름표를 고치지 않음", "아직 app: web이")
    me.edit("service.yaml", r"app: wrong", "app: web")
    me.mqk("apply", "-f", "service.yaml")
    me.passes("service-fix")
    me.rejects("http-open", "통로 없음", "답이 없어요")
    me.open_tunnel()
    me.passes("http-open")

    print("\n[확장과 장애]")
    me.rejects("scale-out", "한 개", "replicas가 1")
    me.mqk("scale", "deployment/web", "--replicas=3")
    me.rollout()
    me.rejects("scale-out", "파일을 고치지 않음", "적용한 파일")
    me.edit("deployment.yaml", r"replicas: 1", "replicas: 3")
    me.mqk("apply", "-f", "deployment.yaml")
    me.rollout()
    me.passes("scale-out")
    me.rejects("pod-failure", "지우지 않음", "그대로예요")
    me.mqk("delete", "pod", "-l", "app=web")
    me.rollout()
    me.rejects("pod-failure", "세 개를 모두 지움", "모두 바뀌었어요")
    me.mqk("delete", me.pod_names()[0])
    me.rollout()
    me.passes("pod-failure")

    print("\n[잘못된 배포와 복구]")
    me.rejects("rollback", "장애를 만들지 않음", "기록이 없어요")
    me.rejects("bad-rollout", "이미지를 바꾸지 않음", "이미지가")
    me.edit("deployment.yaml", r"image: \S+", f"image: {lesson.BAD_IMAGE}")
    me.mqk("apply", "-f", "deployment.yaml")
    me.mqk("rollout", "status", "deployment/web", "--timeout=20s", ok=False)
    me.passes("bad-rollout")
    me.rejects("rollback", "되돌리지 않음", "이미지가")
    me.mqk("rollout", "undo", "deployment/web")
    me.rollout()
    me.rejects("rollback", "파일을 고치지 않음", "적용한 파일")
    me.edit("deployment.yaml", r"image: \S+", f"image: {lesson.GOOD_IMAGE}")
    me.mqk("apply", "-f", "deployment.yaml")
    me.rollout()
    me.close_tunnel()
    me.rejects("rollback", "접속 통로 없음", "답이 없어요")
    me.open_tunnel()
    me.passes("rollback")

    print("\n[정리]")
    me.rejects("app-cleanup", "지우지 않음", "아직 남아 있어요")
    me.rejects("cluster-delete", "지우지 않음", "아직 있어요")
    me.mqk("delete", "-f", "service.yaml", "-f", "deployment.yaml")
    # Pod가 지워지면 port-forward가 스스로 끝날 수 있어, 열린 포트는 직접 만들어 확인한다.
    me.close_tunnel()
    port = int((me.work / "port.txt").read_text("utf-8"))
    with socket.create_server(("127.0.0.1", port)):
        me.rejects("app-cleanup", "포트가 열림", "아직 열려")
    me.passes("app-cleanup")
    me.delete_cluster()
    config.write_bytes(saved)
    me.rejects("cluster-delete", "접속 정보가 남음", "접속 정보가 남았어요")
    me.delete_cluster()
    me.passes("cluster-delete")
    assert me.passed == lesson.STEP_IDS, "검증하지 않은 스텝이 있어요"


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    started = time.monotonic()
    check_lesson_file()
    token = secrets.token_hex(5)
    work = Path(tempfile.mkdtemp(prefix=f"mq-prove-{token}-")).resolve()
    print(f"토큰 {token}\n작업 폴더 {work}")
    me = Learner(work, token)
    before_config = default_kubeconfig_hash()
    before_clusters = set(me.run("kind", "get", "clusters").split())
    assert me.name not in before_clusters

    lesson.prepare(KEY, work, token)
    assert set(me.run("kind", "get", "clusters").split()) == before_clusters, \
        "prepare가 클러스터를 만들었어요"
    try:
        prove(me)
    finally:
        try:
            me.close_tunnel()
        finally:
            me.delete_cluster()  # 이미 없어도 성공한다. 이번 이름만 지운다.
            shutil.rmtree(work, ignore_errors=True)

    assert default_kubeconfig_hash() == before_config, "기본 kubeconfig가 바뀌었어요"
    left = Learner(Path(tempfile.gettempdir()).resolve(), token)
    assert me.name not in left.run("kind", "get", "clusters").split(), "클러스터가 남았어요"
    print(f"\n{len(me.passed)}개 스텝 모두 확인했어요. {time.monotonic() - started:.0f}초 걸렸어요.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
