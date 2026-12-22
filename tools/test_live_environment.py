"""live/environment.py와 live/run.py의 계약. 실제 Docker·kind는 한 번도 부르지 않는다."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

LIVE = Path(__file__).resolve().parents[1] / "live"
TOKEN = "0123456789"
NAME = "mq-" + TOKEN


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


env = load("mq_environment_test", LIVE / "environment.py")
stream = load("mq_stream_test", LIVE / "stream/check.py")


class Fake:
    """docker와 kind를 흉내 낸다. 부른 명령을 모두 적어 둔다."""

    def __init__(self):
        self.calls = []
        self.host = "npipe:////./pipe/dockerDesktopLinuxEngine"
        self.up = True
        self.system, self.os_type = "Docker Desktop", "linux"
        self.container = self.compose = None
        self.node = None
        self.create_error = ""
        self.kubeconfig = f"current-context: kind-{NAME}\n"

    def server(self, health="healthy", token=TOKEN):
        self.container = {
            "Id": "c" * 64, "State": {"Running": True, "Health": {"Status": health}},
            "Config": {"Image": stream.KAFKA_IMAGE, "Labels": {"mq.lab.token": token}},
            "NetworkSettings": {"Ports": {"19092/tcp": [{"HostIp": "127.0.0.1", "HostPort": "23456"}]}}}

    def cluster(self, running=True):
        self.node = {"Id": "d" * 64, "Name": f"/{NAME}-control-plane", "State": {"Running": running}}

    def run(self, _shell, tool, *args, timeout=30.0):
        self.calls.append((tool, *args))
        if tool == "docker" and args[0] == "--context":
            assert args[1] == "desktop-linux"
            args = args[2:]
        elif tool == "docker":
            return 0, json.dumps([{"Endpoints": {"docker": {"Host": self.host}}}]), ""
        found = self.node if any("kind.cluster" in a for a in args) or "d" * 64 in args else self.container
        if args[0] == "info":
            info = {"ServerVersion": "29", "OperatingSystem": self.system, "OSType": self.os_type}
            return (0, json.dumps(info), "") if self.up else (1, "", "down")
        if args[0] == "ps":
            return 0, found["Id"] if found else "", ""
        if args[0] == "inspect":
            return 0, json.dumps([found]), ""
        if args[0] == "compose":
            self.compose = Path(args[args.index("--file") + 1]).read_text("utf-8")
            self.server()
            return 0, "", ""
        if args[0] == "exec":
            return 0, "ok", ""
        if args[0] == "start":
            self.cluster()
            return 0, "", ""
        if args[:2] == ("create", "cluster"):
            if self.create_error:
                return 1, "", self.create_error
            self.cluster()
            return 0, "", ""
        if args[:2] == ("get", "kubeconfig"):
            return 0, self.kubeconfig, ""
        if args[:2] == ("delete", "cluster"):
            return 0, "", ""
        raise AssertionError(args)

    def did(self, word):
        return [c for c in self.calls if word in c]


class EnvironmentTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name).resolve() / "lab"
        self.work.mkdir()
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        (self.work / ".env").write_text(f"LAB_PORT={self.port}\n")
        self.fake = Fake()
        self.launched = []
        for target, name, value in (
                (env._Shell, "run", lambda shell, *a, **k: self.fake.run(shell, *a, **k)),
                (env._Shell, "tool", lambda _s, name: Path(sys.executable)),
                (env, "_launch", self.launch), (env, "_desktop_command", lambda: ["desktop"]),
                (env.time, "sleep", lambda _s: None)):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def launch(self, command):
        self.launched.append(command)
        self.fake.up = True

    def prepare(self, family="stream", key="kafka-basics"):
        return env.prepare(stream, family, key, self.work, TOKEN)

    def require(self, step, family="stream", key="kafka-basics"):
        return env.require(stream, family, key, step, self.work, TOKEN)

    def test_commerce_never_touches_docker(self):
        self.assertEqual(self.prepare("commerce", "order-payout"), "")
        self.require("any", "commerce", "order-payout")
        self.assertEqual(self.fake.calls, [])

    def test_prepare_starts_desktop_only_when_down(self):
        self.prepare()
        self.assertEqual(self.launched, [])
        self.fake.up = False
        self.prepare()
        self.assertEqual(self.launched, [["desktop"]])

    def test_remote_or_wrong_engine_is_refused_without_starting(self):
        for field, value in (("host", "ssh://prod"), ("host", "npipe://server/pipe/docker"),
                             ("host", "tcp://127.0.0.1:2375"), ("system", "Ubuntu"), ("os_type", "windows")):
            with self.subTest(field=field, value=value):
                self.fake = Fake()
                setattr(self.fake, field, value)
                with self.assertRaises(env.Unavailable):
                    self.prepare()
                self.assertEqual((self.launched, self.fake.did("up")), ([], []))

    def test_missing_desktop_gives_install_guide(self):
        self.fake.up = False
        with mock.patch.object(env, "_desktop_command", lambda: None):
            with self.assertRaisesRegex(env.Unavailable, "docs.docker.com"):
                self.prepare()

    def test_compose_ignores_learner_design(self):
        (self.work / "compose.yaml").write_text("services: {evil: {privileged: true}}")
        self.prepare()
        self.assertNotIn("evil", self.fake.compose)
        self.assertIn(f"127.0.0.1:{self.port}:19092", self.fake.compose)
        self.assertIn(f"name: mq-kafka-basics-{TOKEN}", self.fake.compose)
        self.assertNotIn("$", self.fake.compose)
        self.assertIn("--no-recreate", self.fake.did("up")[0])

    def test_both_templates_render(self):
        for key in stream.KEYS:
            self.assertIn(TOKEN, env._compose(stream, key, TOKEN, 23456))

    def test_healthy_server_is_reused_and_foreign_one_left_alone(self):
        self.fake.server()
        self.assertIn("23456", self.prepare())
        self.fake.server(token="f" * 10)
        with self.assertRaises(env.Unavailable):
            self.prepare()
        self.assertEqual(self.fake.did("up"), [])

    def test_bad_or_busy_port(self):
        for text in ("LAB_PORT=80", "LAB_PORT=0.0.0.0:2000", "LAB_PORT=99999", ""):
            (self.work / ".env").write_text(text)
            with self.subTest(text=text), self.assertRaises(env.Unavailable):
                self.prepare()
        with socket.socket() as busy:
            busy.bind(("127.0.0.1", 0))
            busy.listen()
            (self.work / ".env").write_text(f"LAB_PORT={busy.getsockname()[1]}")
            with self.assertRaisesRegex(env.Unavailable, "포트"):
                self.prepare()
        self.assertEqual(self.fake.did("up"), [])

    def test_cluster_create_uses_private_kubeconfig(self):
        self.prepare("cluster", "kubernetes-lab")
        create, = self.fake.did("create")
        path = Path(create[create.index("--kubeconfig") + 1])
        self.assertNotIn(".kube", path.parts)
        self.assertEqual(create[create.index("--name") + 1], NAME)
        self.assertEqual((self.work / "kubeconfig.yaml").read_text("utf-8"), self.fake.kubeconfig)

    def test_cluster_reuse_restart_and_kubeconfig_backup(self):
        self.fake.cluster(running=False)
        (self.work / "kubeconfig.yaml").write_text("mine")
        self.prepare("cluster", "kubernetes-lab")
        self.assertEqual((len(self.fake.did("start")), self.fake.did("create"), self.fake.did("delete")), (1, [], []))
        self.assertEqual((self.work / "kubeconfig.yaml.old").read_text(), "mine")

    def test_failed_create_cleans_only_its_own(self):
        self.fake.create_error = "boom"
        with self.assertRaisesRegex(env.Unavailable, "boom"):
            self.prepare("cluster", "kubernetes-lab")
        self.assertIn(NAME, self.fake.did("delete")[0])
        self.fake = Fake()
        self.fake.create_error = "node(s) already exist for a cluster"
        with self.assertRaises(env.Unavailable):
            self.prepare("cluster", "kubernetes-lab")
        self.assertEqual(self.fake.did("delete"), [])

    def test_second_prepare_waits_for_the_first(self):
        with env._lock(self.work.parent / "kafka-basics.lock"), self.assertRaises(env.Unavailable):
            self.prepare()
        self.prepare()

    def test_require_is_read_only(self):
        with self.assertRaises(env.Unavailable):
            self.require("create-topic")
        with self.assertRaises(env.Unavailable):
            self.require("pod-create", "cluster", "kubernetes-lab")
        self.fake.server("starting")
        with self.assertRaises(env.Unavailable):
            self.require("create-topic")
        self.fake.server()
        self.fake.cluster()
        self.require("create-topic")
        self.require("pod-create", "cluster", "kubernetes-lab")
        self.fake.up = False
        with self.assertRaises(env.Unavailable):
            self.require("docker-ready", "cluster", "kubernetes-lab")
        self.assertEqual(self.launched, [])
        for word in ("up", "create", "start", "delete"):
            self.assertEqual(self.fake.did(word), [])

    def test_steps_without_infrastructure_are_skipped(self):
        self.fake.up = False
        for family, steps in env.SKIP.items():
            known = {row["id"] for path in (LIVE / family).glob("*.json")
                     for row in json.loads(path.read_text("utf-8"))}
            self.assertLessEqual(steps, known)
            for step in steps:
                self.require(step, family)
        self.assertEqual(self.fake.calls, [])


class ShellTest(unittest.TestCase):
    def test_child_environment_and_learner_binaries(self):
        with tempfile.TemporaryDirectory() as root:
            work = Path(root).resolve() / "labs/lab"
            tools, temporary = Path(root).resolve() / "bin", Path(root).resolve() / "tmp"
            for folder in (work, tools, temporary):
                folder.mkdir(parents=True)
            for folder in (work, tools):
                for name in ("docker", "docker.exe"):
                    (folder / name).write_bytes(b"")
                    (folder / name).chmod(0o755)
            changed = {"PATH": os.pathsep.join([".", str(work), str(tools)]), "DOCKER_HOST": "ssh://prod",
                       "KUBECONFIG": "mine", "KIND_CLUSTER_NAME": "x", "COMPOSE_FILE": "x"}
            with mock.patch.dict(os.environ, changed):
                shell = env._Shell(work, temporary)
                self.assertEqual(shell.tool("docker").parent, tools)
                child = shell.environment()
            for name in ("DOCKER_HOST", "KIND_CLUSTER_NAME", "COMPOSE_FILE"):
                self.assertNotIn(name, child)
            self.assertEqual(child["DOCKER_CONTEXT"], "desktop-linux")
            self.assertEqual(Path(child["KUBECONFIG"]).parent, temporary)
            self.assertNotIn(str(work), child["PATH"].split(os.pathsep))

    def test_real_process_output_and_timeout(self):
        with tempfile.TemporaryDirectory() as root:
            shell = env._Shell(Path(root).resolve() / "labs/lab", root)
            with mock.patch.object(env._Shell, "tool", lambda _s, _n: Path(sys.executable)):
                self.assertEqual(shell.run("x", "-c", "print('ok')")[:2], (0, "ok" + os.linesep))
                self.assertIsNone(shell.run("x", "-c", "import time; time.sleep(60)", timeout=1)[0])


class RunnerTest(unittest.TestCase):
    """run.py를 앱과 같은 방식으로 실행한다. 환경 모듈은 가짜로 바꾼다."""

    def call(self, root, family, step, operation):
        return subprocess.run(
            [sys.executable, "-I", "-X", "utf8", "live/run.py", family, "lab", step, operation,
             str(root / "labs/lab")], cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=60)

    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            (root / "labs").mkdir()
            for family in ("stream", "commerce"):
                (root / "live" / family).mkdir(parents=True)
                (root / "live" / family / "check.py").write_text(
                    "def prepare(*a): pass\ndef check(k, step, w, t):\n"
                    "    if step == 'wrong': raise RuntimeError('no')\n    return 'evidence'\n")
            shutil.copy(LIVE / "run.py", root / "live/run.py")
            (root / "live/environment.py").write_text(
                "class Unavailable(RuntimeError): pass\n"
                "def prepare(*a): raise Unavailable('down')\n"
                "def require(lab, family, key, step, work, token):\n"
                "    if step == 'server': raise Unavailable('down')\n")
            done = self.call(root, "stream", "server", "prepare")
            self.assertEqual(done.returncode, 2, done.stderr)
            self.assertIn("실습 폴더", done.stdout)
            self.assertTrue(done.stderr.startswith("환경 준비 필요"))
            done = self.call(root, "stream", "server", "check")
            self.assertEqual(done.returncode, 2)
            self.assertTrue(done.stderr.startswith("환경 준비 필요"))
            self.assertEqual(self.call(root, "stream", "wrong", "check").returncode, 1)
            self.assertEqual(self.call(root, "stream", "fine", "check").stdout.strip(), "evidence")
            (root / "live/environment.py").unlink()
            self.assertEqual(self.call(root, "commerce", "fine", "prepare").returncode, 0)
            self.assertEqual(self.call(root, "commerce", "fine", "check").stdout.strip(), "evidence")


if __name__ == "__main__":
    unittest.main()
