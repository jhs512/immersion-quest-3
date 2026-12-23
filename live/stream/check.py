"""Kafka·Elasticsearch 실행형 수업의 준비와 판정이에요. 표준 라이브러리만 써요.

prepare(key, work, token): 빈 작업 폴더에 준비물을 만들어요. 서버는 켜지 않아요.
check(key, step, work, token): 실제 상태를 확인해요. 성공하면 근거를 돌려주고,
아니면 RuntimeError를 던져요.

- 판정은 desktop-linux 컨텍스트의 토큰이 맞는 컨테이너에만 접근해요.
- 판정이 서버에 쓰는 것은 스프링 통합 테스트의 임의 이름 토픽·인덱스뿐이에요.
- 스프링 판정은 학습자의 Java 코드를 실제로 실행해요.
"""

import json
import os
import random
import re
import shutil
import signal
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXAMPLE = HERE.parent.parent / "examples" / "backend-advanced"
CONTEXT = "desktop-linux"
MARKER = ".mq-lab.json"
KAFKA_IMAGE = "apache/kafka:4.1.0"
ES_IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:8.18.0"
KEYS = {
    "kafka-basics": "kafka",
    "spring-kafka": "kafka",
    "elasticsearch-basics": "elasticsearch",
    "spring-elasticsearch": "elasticsearch",
}
IMAGES = {"kafka": KAFKA_IMAGE, "elasticsearch": ES_IMAGE}
# 컨테이너 안쪽 포트예요. 바깥 포트는 .env의 LAB_PORT예요.
INNER_PORT = {"kafka": "19092/tcp", "elasticsearch": "9200/tcp"}

JAVA = "src/main/java/com/example/practice/"
RES = "src/main/resources/"
TEST = "src/test/java/com/example/practice/"
# 판정용 임시 프로젝트에 원본 그대로 넣는 파일이에요.
TRUSTED = ["pom.xml", JAVA + "PracticeApplication.java", JAVA + "PracticeNames.java"]
# 학습자 폴더에서 가져오는 파일은 이 목록뿐이에요.
LEARNER = {
    "spring-kafka": [
        RES + "application.yml",
        JAVA + "order/OrderTopicConfig.java",
        JAVA + "order/OrderProducer.java",
        JAVA + "order/OrderListeners.java",
    ],
    "spring-elasticsearch": [
        RES + "application.yml",
        RES + "es/product-settings.json",
        RES + "es/product-mapping.json",
        JAVA + "search/Initials.java",
        JAVA + "search/Product.java",
        JAVA + "search/ProductSearch.java",
    ],
}
DEMO = {
    "spring-kafka": JAVA + "order/OrderDemo.java",
    "spring-elasticsearch": JAVA + "search/SearchDemo.java",
}

# ---------------------------------------------------------------- 준비물

KAFKA_COMPOSE = """\
# 이 수업 전용 Kafka 서버예요. 이름에 토큰이 있어 다른 컨테이너와 섞이지 않아요.
name: @PROJECT@

services:
  kafka:
    image: apache/kafka:4.1.0
    labels:
      mq.lab.token: "@TOKEN@"
    ports:
      # 이 컴퓨터에서만 열려요. 포트 번호는 .env에 있어요.
      - "127.0.0.1:${LAB_PORT}:19092"
    environment:
      KAFKA_NODE_ID: 1
      KAFKA_PROCESS_ROLES: broker,controller
      # 컨테이너 안에서는 9092, 바깥의 앱은 LAB_PORT로 접속해요.
      KAFKA_LISTENERS: PLAINTEXT://:9092,PLAINTEXT_HOST://:19092,CONTROLLER://:9093
      KAFKA_ADVERTISED_LISTENERS: PLAINTEXT://localhost:9092,PLAINTEXT_HOST://127.0.0.1:${LAB_PORT}
      KAFKA_INTER_BROKER_LISTENER_NAME: PLAINTEXT
      KAFKA_CONTROLLER_LISTENER_NAMES: CONTROLLER
      KAFKA_LISTENER_SECURITY_PROTOCOL_MAP: CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT,PLAINTEXT_HOST:PLAINTEXT
      KAFKA_CONTROLLER_QUORUM_VOTERS: 1@localhost:9093
      # 서버가 하나라서 복제 수를 1로 둬요.
      KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1
      KAFKA_TRANSACTION_STATE_LOG_REPLICATION_FACTOR: 1
      KAFKA_TRANSACTION_STATE_LOG_MIN_ISR: 1
      KAFKA_GROUP_INITIAL_REBALANCE_DELAY_MS: 0
      # 토픽 이름을 잘못 적으면 몰래 만들지 않고 알려 줘요.
      KAFKA_AUTO_CREATE_TOPICS_ENABLE: "false"
    healthcheck:
      test: ["CMD", "/opt/kafka/bin/kafka-topics.sh", "--bootstrap-server", "localhost:9092", "--list"]
      interval: 10s
      timeout: 10s
      retries: 18
"""

ES_COMPOSE = """\
# 이 수업 전용 검색 서버예요. 이름에 토큰이 있어 다른 컨테이너와 섞이지 않아요.
name: @PROJECT@

services:
  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:8.18.0
    labels:
      mq.lab.token: "@TOKEN@"
    ports:
      # 이 컴퓨터에서만 열려요. 포트 번호는 .env에 있어요.
      - "127.0.0.1:${LAB_PORT}:9200"
    environment:
      cluster.name: mq-@TOKEN@
      # 노드 하나로 실습해요. 보안은 로컬 실습이라 껐어요.
      discovery.type: single-node
      xpack.security.enabled: "false"
      # 디스크가 많이 찬 컴퓨터에서도 작은 실습은 돌아가게 해요.
      cluster.routing.allocation.disk.threshold_enabled: "false"
      ES_JAVA_OPTS: "-Xms512m -Xmx512m"
    healthcheck:
      test: ["CMD-SHELL", "curl -fs http://localhost:9200/_cluster/health || exit 1"]
      interval: 5s
      timeout: 5s
      retries: 48
"""

KAFKA_YML = """\
spring:
  main:
    web-application-type: none
  kafka:
    # 아직 없는 주소예요. 내 Kafka의 포트로 바꿔요.
    bootstrap-servers: 127.0.0.1:1

logging:
  level:
    root: warn
    com.example.practice: info
"""

ES_YML = """\
spring:
  main:
    web-application-type: none
  elasticsearch:
    # 아직 없는 주소예요. 내 검색 서버의 포트로 바꿔요.
    uris: http://127.0.0.1:1

logging:
  level:
    root: warn
    com.example.practice: info
"""

ES_SETTINGS = """\
{
  "analysis": {
    "analyzer": {
      "practice_whitespace": {
        "type": "custom",
        "tokenizer": "whitespace",
        "filter": ["lowercase"]
      }
    }
  }
}
"""

ES_MAPPING = """\
{
  "properties": {
    "name": {
      "type": "text",
      "analyzer": "practice_whitespace"
    },
    "initials": {
      "type": "text"
    }
  }
}
"""


def _validate(key, work, token):
    if key not in KEYS:
        raise RuntimeError("알 수 없는 수업이에요.")
    if not re.fullmatch(r"[0-9a-f]{10}", token or ""):
        raise RuntimeError("실습 토큰이 올바르지 않아요. 실습을 새로 준비하세요.")
    work = Path(work)
    if not work.is_absolute() or not work.is_dir():
        raise RuntimeError("실습 폴더를 찾지 못했어요. 실습을 새로 준비하세요.")
    return work


def _project(key, token):
    return f"mq-{key}-{token}"


def _free_port():
    # 임시 포트 범위를 피해서 골라요. 다시 켜도 같은 번호를 쓰기 위해서예요.
    for port in random.sample(range(20000, 40000), 200):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise RuntimeError("빈 포트를 찾지 못했어요. 쓰지 않는 서버를 끄고 다시 준비하세요.")


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as out:
        out.write(text)


def _example(rel):
    path = EXAMPLE / rel
    if not path.is_file():
        raise RuntimeError(f"앱에 들어 있어야 할 예제 파일이 없어요: {rel}")
    return path.read_text(encoding="utf-8")


def _swap(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError("예제 원본이 바뀌어 준비 코드를 만들지 못했어요. 앱을 업데이트하세요.")
    return text.replace(old, new)


def _cut(text, start, end, new):
    """start부터 end까지(둘 다 포함)를 new로 바꿔요."""
    a = text.find(start)
    b = text.find(end, a)
    if a < 0 or b < 0:
        raise RuntimeError("예제 원본이 바뀌어 준비 코드를 만들지 못했어요. 앱을 업데이트하세요.")
    return text[:a] + new + text[b + len(end):]


def _spring_files(key):
    files = {rel: _example(rel) for rel in TRUSTED}
    files[DEMO[key]] = _example(DEMO[key])
    if key == "spring-kafka":
        files[RES + "application.yml"] = KAFKA_YML
        files[JAVA + "order/OrderTopicConfig.java"] = _swap(
            _swap(
                _example(JAVA + "order/OrderTopicConfig.java"),
                "// 파티션을 하나로 둬야 오프셋 0, 1, 2가 한 줄로 이어져요.",
                "// 파티션은 주문을 적는 줄이에요. 지금은 세 줄이에요.",
            ),
            ".partitions(1)",
            ".partitions(3)",
        )
        files[JAVA + "order/OrderProducer.java"] = _cut(
            _example(JAVA + "order/OrderProducer.java"),
            "        // 앞은 보낼 곳(토픽)",
            "meta.offset());",
            "        // 이 아래 한 줄을 Kafka에 보내는 코드로 바꿔요.\n"
            '        log.info("[아직] 주문={} 보내는 코드가 없어요", order);',
        )
        text = _example(JAVA + "order/OrderListeners.java")
        for group in ("deliveryGroup", "statsGroup"):
            text = _swap(
                text,
                '    @KafkaListener(topics = "#{@practiceNames.orderTopic}", groupId = "#{@practiceNames.%s}")\n' % group,
                "",
            )
        files[JAVA + "order/OrderListeners.java"] = text
    else:
        files[RES + "application.yml"] = ES_YML
        files[RES + "es/product-settings.json"] = ES_SETTINGS
        files[RES + "es/product-mapping.json"] = ES_MAPPING
        files[JAVA + "search/Initials.java"] = _swap(
            _example(JAVA + "search/Initials.java"),
            "out.append(CHOSEONG[(c - FIRST) / PER_CHOSEONG]);",
            "out.append(c); // 아직 글자를 그대로 넣어요",
        )
        files[JAVA + "search/Product.java"] = _swap(
            _example(JAVA + "search/Product.java"),
            "this.initials = Initials.extract(name);",
            'this.initials = ""; // 아직 비어 있어요',
        )
        files[JAVA + "search/ProductSearch.java"] = _cut(
            _example(JAVA + "search/ProductSearch.java"),
            "        NativeQuery query;",
            ".toList();",
            "        // 이 아래 한 줄을 검색 코드로 바꿔요.\n        return List.of();",
        )
        files[TEST + "search/InitialsTest.java"] = _example(TEST + "search/InitialsTest.java")
    return files


def prepare(key, work, token):
    work = _validate(key, work, token)
    if any(work.iterdir()):
        raise RuntimeError("실습 폴더가 비어 있지 않아요. 새 폴더로 다시 준비하세요.")
    service = KEYS[key]
    # 원본을 모두 읽은 다음에 써요. 중간에 실패해 반쪽 폴더가 남지 않아요.
    files = _spring_files(key) if key in LEARNER else {}
    compose = KAFKA_COMPOSE if service == "kafka" else ES_COMPOSE
    files["compose.yaml"] = compose.replace("@PROJECT@", _project(key, token)).replace("@TOKEN@", token)
    files[".env"] = f"LAB_PORT={_free_port()}\n"
    for rel, text in files.items():
        _write(work / rel, text)


# ---------------------------------------------------------------- 실행 도구


def _env():
    env = dict(os.environ)
    for name in list(env):
        upper = name.upper()
        if upper.startswith(("SPRING_", "COMPOSE_", "LOGGING_")) or upper in (
            "DOCKER_HOST", "DOCKER_CONTEXT", "MAVEN_ARGS",
        ):
            del env[name]
    return env


def _find(name, work, advice):
    found = shutil.which(name)
    if not found:
        raise RuntimeError(f"{name} 명령을 찾지 못했어요. {advice}")
    path = Path(found).resolve()
    # Windows는 현재 폴더의 같은 이름 파일을 먼저 찾기도 해요.
    if path.is_relative_to(Path(work).resolve()):
        raise RuntimeError(f"실습 폴더 안의 {name} 파일은 실행하지 않아요. 그 파일을 지우세요.")
    return str(path)


def _decode(raw):
    for encoding in ("utf-8", "cp949"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", "replace")


def _kill_tree(process):
    try:
        if os.name == "nt":
            taskkill = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "taskkill.exe"
            subprocess.run(
                [str(taskkill), "/PID", str(process.pid), "/T", "/F"],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        else:
            os.killpg(process.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        pass
    process.kill()
    process.wait(timeout=20)


def _run(args, timeout, cwd=None, env=None):
    """(종료 코드, 표준 출력, 표준 오류)를 돌려줘요. 셸을 거치지 않아요."""
    options = {}
    if os.name == "nt":
        options["creationflags"] = subprocess.CREATE_NO_WINDOW
    else:
        options["start_new_session"] = True
    # 파이프 대신 파일로 받아요. 손자 프로세스가 남아도 판정이 멈추지 않아요.
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            process = subprocess.Popen(
                args, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                cwd=str(cwd or HERE), env=env or _env(), **options,
            )
        except OSError as error:
            raise RuntimeError(f"{Path(args[0]).stem}을 실행하지 못했어요. 설치를 확인하세요.") from error
        try:
            code = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_tree(process)
            raise RuntimeError(f"{timeout}초 안에 확인이 끝나지 않았어요. 서버 상태를 본 뒤 다시 확인하세요.") from None
        out.seek(0)
        err.seek(0)
        return code, _decode(out.read()), _decode(err.read())


class _Docker:
    """desktop-linux 컨텍스트에서만 읽는 도구예요."""

    def __init__(self, work):
        self.exe = _find("docker", work, "Docker Desktop을 설치하고 터미널을 다시 여세요.")
        code, host, _ = _run(
            [self.exe, "context", "inspect", CONTEXT, "--format", "{{.Endpoints.docker.Host}}"], 20
        )
        if code or not host.strip().startswith(("npipe://", "unix://")):
            raise RuntimeError("이 컴퓨터의 desktop-linux 컨텍스트가 없어요. Docker Desktop을 설치하고 켜세요.")
        code, system, _ = self.raw("info", "--format", "{{.OperatingSystem}}")
        if code or "Docker Desktop" not in system:
            raise RuntimeError("Docker Desktop에 연결하지 못했어요. 앱을 켜고 Engine running을 기다리세요.")

    def raw(self, *args, timeout=60):
        return _run([self.exe, "--context", CONTEXT, *args], timeout)

    def out(self, *args, timeout=60):
        code, out, err = self.raw(*args, timeout=timeout)
        if code:
            raise RuntimeError("Docker 상태를 읽지 못했어요. 잠시 뒤 다시 확인하세요.\n" + err.strip()[-300:])
        return out


def _server(key, work, token):
    """토큰이 맞고 건강한 내 컨테이너만 돌려줘요. (docker, 컨테이너 id, 바깥 포트, 전체 정보)"""
    docker = _Docker(work)
    service = KEYS[key]
    ids = docker.out(
        "ps", "-aq", "--no-trunc", "--filter", f"label=com.docker.compose.project={_project(key, token)}"
    ).split()
    found = None
    for info in json.loads(docker.out("inspect", *ids)) if ids else []:
        labels = info["Config"].get("Labels") or {}
        if (
            labels.get("com.docker.compose.service") == service
            and labels.get("mq.lab.token") == token
            and info["Config"].get("Image") == IMAGES[service]
        ):
            found = info
    if not found:
        raise RuntimeError("이 실습의 서버가 없어요. 실습 폴더에서 docker compose up -d --wait를 실행하세요.")
    state = found["State"]
    if not state.get("Running"):
        raise RuntimeError("서버가 꺼져 있어요. docker compose logs --tail 30으로 원인을 보고 다시 켜세요.")
    if (state.get("Health") or {}).get("Status") != "healthy":
        raise RuntimeError("서버가 아직 준비 중이에요. docker compose ps에서 healthy가 보이면 다시 확인하세요.")
    bindings = (found["NetworkSettings"].get("Ports") or {}).get(INNER_PORT[service]) or []
    ports = [b["HostPort"] for b in bindings if b.get("HostIp") == "127.0.0.1"]
    if not ports:
        raise RuntimeError("127.0.0.1에 열린 실습 포트가 없어요. compose.yaml을 되돌리고 서버를 다시 만드세요.")
    return docker, found["Id"], int(ports[0]), found


def _marker(work):
    try:
        value = json.loads((work / MARKER).read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def _start_server(key, work, token):
    _, cid, port, info = _server(key, work, token)
    if KEYS[key] == "elasticsearch":
        _es_ready(port, token)
    # 정리 스텝에서 이름 없는 볼륨까지 지워졌는지 보려고 적어 둬요.
    old = _marker(work).get("volumes")
    volumes = {v for v in old if isinstance(v, str)} if isinstance(old, list) else set()
    volumes |= {m["Name"] for m in info.get("Mounts", []) if m.get("Type") == "volume" and m.get("Name")}
    if (work / MARKER).is_symlink():
        raise RuntimeError("연결된 상태 파일은 사용할 수 없어요.")
    _write(work / MARKER, json.dumps({"token": token, "volumes": sorted(volumes)}))
    return f"내 서버가 healthy예요. 컨테이너 {cid[:12]}, 이 컴퓨터의 포트는 {port}예요."


def _cleanup(key, work, token):
    marker = _marker(work)
    if marker.get("token") != token:
        raise RuntimeError("서버를 켠 기록이 없어요. 서버 켜기 스텝부터 확인하세요.")
    docker = _Docker(work)
    label = f"label=com.docker.compose.project={_project(key, token)}"
    if docker.out("ps", "-aq", "--filter", label).split():
        raise RuntimeError("컨테이너가 남아 있어요. 실습 폴더에서 docker compose down -v를 실행하세요.")
    if docker.out("network", "ls", "-q", "--filter", label).split():
        raise RuntimeError("실습 네트워크가 남아 있어요. docker compose down -v를 다시 실행하세요.")
    present = set(docker.out("volume", "ls", "-q").split())
    volumes = marker.get("volumes")
    left = [v for v in volumes if v in present] if isinstance(volumes, list) else []
    if docker.out("volume", "ls", "-q", "--filter", label).split() or left:
        names = "\n".join(f"docker volume rm {v}" for v in left)
        raise RuntimeError("볼륨이 남아 있어요. -v를 빼고 정리했다면 아래 명령으로 지우세요.\n" + names)
    return "이 실습의 컨테이너·네트워크·볼륨이 모두 없어졌어요."


# ---------------------------------------------------------------- Kafka 기초


class _Kafka:
    def __init__(self, work, token):
        self.docker, self.cid, _, _ = _server("kafka-basics", work, token)

    def tool(self, name, *args):
        return self.docker.raw(
            "exec", self.cid, f"/opt/kafka/bin/{name}.sh", "--bootstrap-server", "localhost:9092", *args,
            timeout=60,
        )

    def ends(self, topic):
        """파티션마다 다음에 적힐 오프셋이에요."""
        code, out, err = self.tool("kafka-topics", "--list")
        if code:
            raise RuntimeError("토픽 목록을 읽지 못했어요. 잠시 뒤 다시 확인하세요.\n" + err.strip()[-300:])
        if topic not in out.split():
            raise RuntimeError(f"토픽 {topic}이 없어요. 이름을 확인하고 --create 명령을 실행하세요.")
        code, out, err = self.tool("kafka-get-offsets", "--topic", topic)
        rows = re.findall(rf"^{re.escape(topic)}:(\d+):(\d+)\s*$", out, re.M)
        if code or not rows:
            raise RuntimeError("오프셋을 읽지 못했어요. 잠시 뒤 다시 확인하세요.\n" + err.strip()[-300:])
        return {int(p): int(n) for p, n in rows}

    def records(self, topic, ends):
        """그룹 없이 읽어요. 학습자 그룹의 위치는 그대로예요. (파티션, 오프셋, 키, 값)"""
        found = []
        for partition, end in ends.items():
            if not end:
                continue
            _, out, err = self.tool(
                "kafka-console-consumer", "--topic", topic, "--partition", str(partition),
                "--offset", "earliest", "--max-messages", str(min(end, 200)), "--timeout-ms", "15000",
                "--property", "print.offset=true", "--property", "print.key=true",
            )
            rows = re.findall(r"^Offset:(\d+)\t([^\t\r\n]*)\t([^\r\n]*)", out, re.M)
            if not rows:
                raise RuntimeError("보관된 주문을 읽지 못했어요. 잠시 뒤 다시 확인하세요.\n" + err.strip()[-300:])
            found += [(partition, int(o), k, v.strip()) for o, k, v in rows]
        return found

    def committed(self, group, topic):
        """그룹이 저장한 위치예요. 아직 없으면 None이에요."""
        _, out, _ = self.tool("kafka-consumer-groups", "--describe", "--group", group)
        header = None
        for line in out.splitlines():
            cells = line.split()
            if "CURRENT-OFFSET" in cells:
                header = cells
            elif header and len(cells) >= len(header):
                row = dict(zip(header, cells))
                if row.get("GROUP") == group and row.get("TOPIC") == topic and row.get("PARTITION") == "0":
                    value = row["CURRENT-OFFSET"]
                    return int(value) if value.isdigit() else None
        return None


def _offset_of(records, value, advice):
    for _, offset, _, text in records:
        if text == value:
            return offset
    raise RuntimeError(f"orders에서 주문 {value}를 찾지 못했어요. {advice}")


def _kafka_basics(step, work, token):
    kafka = _Kafka(work, token)
    if step == "orders-by-key":
        topic = "orders-by-key"
        ends = kafka.ends(topic)
        if len(ends) != 2:
            raise RuntimeError(f"파티션이 {len(ends)}개예요. 토픽을 지우고 --partitions 2로 다시 만드세요.")
        places = {}
        for partition, _, name, _ in kafka.records(topic, ends):
            places.setdefault(name, []).append(partition)
        for name, least in (("kim", 2), ("lee", 1)):
            if len(places.get(name, [])) < least:
                raise RuntimeError(f"키가 {name}인 주문이 {least}건 이상 필요해요. parse.key 옵션을 넣고 다시 보내세요.")
        if len(set(places["kim"])) != 1:
            raise RuntimeError("kim 주문이 다른 줄로 갈렸어요. 토픽을 지우고 처음부터 다시 만드세요.")
        return f"kim의 주문 {len(places['kim'])}건이 모두 파티션 {places['kim'][0]}에 있어요."

    ends = kafka.ends("orders")
    if len(ends) != 1:
        raise RuntimeError(f"orders의 파티션이 {len(ends)}개예요. 토픽을 지우고 --partitions 1로 다시 만드세요.")
    end = ends[0]
    if step == "create-topic":
        return f"orders 토픽이 있고 파티션은 한 줄이에요. 다음 오프셋은 {end}예요."
    if not end:
        raise RuntimeError("orders가 비어 있어요. 생산자에서 글자를 넣고 Enter까지 눌렀는지 보세요.")
    records = kafka.records("orders", ends)
    a = _offset_of(records, "A", "대문자 A를 한 줄로 보내세요.")
    if step == "send-first":
        return f"주문 A가 오프셋 {a}에 보관돼 있어요. 지금 {end}건이 있어요."

    delivery = kafka.committed("delivery", "orders")
    if step == "first-group":
        if delivery is None or delivery <= a:
            raise RuntimeError("delivery 그룹이 아직 A를 읽지 않았어요. --group delivery로 읽으세요.")
        return f"delivery 그룹이 A를 읽었어요. 다음에 읽을 위치는 {delivery}예요."
    b = _offset_of(records, "B", "B를 한 줄로 보내세요.")
    if step == "resume-group":
        if delivery is None or delivery <= b:
            raise RuntimeError("delivery 그룹이 아직 B를 읽지 않았어요. 같은 그룹 이름으로 다시 읽으세요.")
        return f"delivery 그룹이 이어서 읽었어요. 저장된 위치가 {delivery}로 움직였어요."
    stats = kafka.committed("stats", "orders")
    if step == "second-group":
        if stats is None or stats <= b:
            raise RuntimeError("stats 그룹이 A와 B를 다 읽지 않았어요. --group stats로 두 건을 읽으세요.")
        return f"stats 그룹도 처음부터 읽었어요. 위치는 delivery {delivery}, stats {stats}예요."
    c = _offset_of(records, "C", "C를 한 줄로 보내세요.")
    if step == "see-lag":
        if delivery is None or end - delivery < 1:
            raise RuntimeError("delivery 그룹에 밀린 주문이 없어요. 읽지 말고 C를 한 번 더 보내세요.")
        return f"delivery의 LAG이 실제로 {end - delivery}예요. 끝은 {end}, 읽은 위치는 {delivery}예요."
    if step == "catch-up":
        if delivery is None or delivery <= c or delivery != end:
            raise RuntimeError("delivery에 아직 밀린 주문이 있어요. delivery로 남은 주문을 읽으세요.")
        if stats is None or stats >= end:
            raise RuntimeError("stats까지 끝까지 읽었어요. 비교하려면 C를 더 보내고 delivery만 읽으세요.")
        return f"delivery의 LAG은 0이고 stats의 LAG은 {end - stats}예요. 위치를 따로 가져요."
    if step == "rewind":
        if stats != 0:
            raise RuntimeError(f"stats의 위치가 {stats}예요. --to-earliest와 --execute를 확인하고 다시 실행하세요.")
        return f"stats의 위치가 0으로 돌아갔어요. 주문 {end}건은 그대로 남아 있어요."
    if step == "read-again":
        if stats != end:
            raise RuntimeError("stats가 아직 끝까지 읽지 않았어요. 읽는 명령을 한 번 더 실행하세요.")
        return f"stats가 {end}건을 다시 읽어 위치가 {stats}가 됐어요."
    raise RuntimeError("알 수 없는 스텝이에요.")


# ---------------------------------------------------------------- Elasticsearch 기초


def _es(port, method, path, body=None):
    """(상태 코드, 응답)이에요. 읽기 요청에만 써요."""
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", data=data, method=method,
        headers={"Content-Type": "application/json"},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=20) as response:
            return response.status, json.loads(response.read(2_000_000).decode("utf-8"))
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.loads(error.read(200_000).decode("utf-8"))
        except ValueError:
            return error.code, {}
    except (OSError, ValueError) as error:
        raise RuntimeError("검색 서버가 답하지 않아요. docker compose ps로 상태를 확인하세요.") from error


def _es_ready(port, token):
    status, body = _es(port, "GET", "/")
    if status != 200 or body.get("cluster_name") != f"mq-{token}":
        raise RuntimeError("이 포트의 서버가 내 실습 서버가 아니에요. compose.yaml을 되돌리고 다시 만드세요.")


def _doc(port, index, number):
    status, body = _es(port, "GET", f"/{index}/_doc/{number}")
    if status != 200 or not body.get("found"):
        raise RuntimeError(f"{index}에 {number}번 상품이 없어요. curl 응답의 error 내용을 확인하세요.")
    return body


def _need(port, index, number, **fields):
    body = _doc(port, index, number)
    for name, want in fields.items():
        got = body["_source"].get(name)
        if got != want:
            raise RuntimeError(
                f"{index}의 {number}번 {name} 값이 ‘{got}’예요. ‘{want}’로 고쳐 저장하고 다시 등록하세요."
            )
    return body


def _hits(port, index, query, want=None):
    """검색해서 상품 번호를 모아요. 막 저장한 상품은 잠깐 기다려요."""
    found = set()
    for _ in range(4):
        status, body = _es(port, "POST", f"/{index}/_search", {"query": query})
        if status != 200:
            reason = (body.get("error") or {}) if isinstance(body.get("error"), dict) else {}
            raise RuntimeError("검색 서버가 요청을 거절했어요. " + str(reason.get("reason", status))[:300])
        found = {hit["_id"] for hit in body["hits"]["hits"]}
        if want is None or found == want:
            break
        time.sleep(1)
    return found


def _query_file(work, name, kind, field):
    """학습자가 만든 검색 파일이에요. 이 스텝의 조건 하나만 받아요."""
    text = _read_file(work, name)
    try:
        body = json.loads(text)
    except ValueError as error:
        raise RuntimeError(f"{name}의 JSON 형식이 깨졌어요. 따옴표·괄호·쉼표를 확인하세요. ({error})") from None
    query = body.get("query") if isinstance(body, dict) else None
    if not isinstance(query, dict) or list(query) != [kind] or not isinstance(query[kind], dict) or list(query[kind]) != [field]:
        raise RuntimeError(f"{name}의 query 안에 {kind}와 {field}만 있어야 해요. 안내한 모양과 비교하세요.")
    value = query[kind][field]
    if not isinstance(value, str) or not value.strip():
        raise RuntimeError(f"{name}의 {field} 값에 검색어를 넣으세요.")
    return query, value


def _read_file(work, rel):
    path = work / rel
    if not path.is_file():
        raise RuntimeError(f"{rel} 파일이 없어요. 파일 이름 끝에 .txt가 붙지 않았는지도 보세요.")
    if path.is_symlink() or not path.resolve().is_relative_to(work.resolve()):
        raise RuntimeError(f"{rel}은 실습 폴더 안의 보통 파일이어야 해요.")
    if path.stat().st_size > 100_000:
        raise RuntimeError(f"{rel}이 너무 커요. 안내한 내용만 남기세요.")
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise RuntimeError(f"{rel}을 UTF-8로 다시 저장하세요.") from None


NOTEBOOK = "노트북 거치대"


def _es_basics(step, work, token):
    _, _, port, _ = _server("elasticsearch-basics", work, token)
    _es_ready(port, token)
    if step == "add-product":
        body = _need(port, "products", 1, name=NOTEBOOK)
        return f"products에 1번 ‘{body['_source']['name']}’이 있어요. 버전은 {body['_version']}이에요."
    if step == "add-second":
        body = _doc(port, "products", 2)
        if "마우스" not in str(body["_source"].get("name")):
            raise RuntimeError("2번 상품의 name에 마우스가 없어요. product-2.json을 확인하고 다시 등록하세요.")
        return f"2번 ‘{body['_source']['name']}’이 들어갔어요. 이제 상품이 둘이에요."
    if step == "update-product":
        body = _need(port, "products", 2, name="마우스")
        if body["_version"] < 2:
            raise RuntimeError("2번이 처음 등록한 상태예요. 이름을 고친 파일을 같은 2번으로 다시 보내세요.")
        return f"2번이 ‘마우스’로 바뀌었고 버전이 {body['_version']}가 됐어요."
    if step == "match-search":
        query, value = _query_file(work, "search-match.json", "match", "name")
        found = _hits(port, "products", query, {"1"})
        if found != {"1"}:
            raise RuntimeError(f"‘{value}’로 찾은 번호가 {sorted(found)}예요. 노트북으로 1번만 찾게 고치세요.")
        return f"내 검색 파일을 실제로 보냈어요. ‘{value}’로 1번 상품만 찾았어요."
    if step == "term-search":
        query, value = _query_file(work, "search-term.json", "term", "name")
        if _hits(port, "products", {"match": {"name": value}}, {"1"}) != {"1"}:
            raise RuntimeError("검색어는 1번 상품의 전체 이름 ‘노트북 거치대’로 적으세요.")
        found = _hits(port, "products", query)
        if found:
            raise RuntimeError("term이 상품을 찾았어요. 낱말 하나 말고 전체 이름을 넣어 비교하세요.")
        return f"같은 ‘{value}’인데 term은 0건, match는 1건이에요."

    def mapping(index):
        status, body = _es(port, "GET", f"/{index}/_mapping")
        if status != 200:
            raise RuntimeError(f"{index} 인덱스가 없어요. 만들기 명령의 응답을 확인하세요.")
        return body[index]["mappings"].get("properties", {})

    if step == "create-shop":
        fields = mapping("shop")
        kinds = (fields.get("name", {}).get("type"), fields.get("initials", {}).get("type"))
        if kinds != ("text", "keyword"):
            raise RuntimeError(f"필드 종류가 {kinds}예요. shop을 DELETE로 지우고 파일을 고쳐 다시 만드세요.")
        return "shop의 name은 text, initials는 keyword예요."
    if step == "add-initials":
        _need(port, "shop", 1, name=NOTEBOOK, initials="ㄴㅌㅂㄱㅊㄷ")
        _need(port, "shop", 2, name="마우스", initials="ㅁㅇㅅ")
        return "두 상품에 이름과 초성이 함께 저장됐어요."
    if step == "initials-search":
        query, value = _query_file(work, "search-initials.json", "prefix", "initials")
        if value != "ㄴㅌㅂ":
            raise RuntimeError("비교를 마쳤으면 검색어를 ㄴㅌㅂ으로 되돌리고 저장하세요.")
        if _hits(port, "shop", query, {"1"}) != {"1"}:
            raise RuntimeError("ㄴㅌㅂ으로 1번이 나오지 않아요. 상품의 initials 값을 확인하세요.")
        if _hits(port, "shop", {"prefix": {"initials": "ㄱㅊㄷ"}}):
            raise RuntimeError("중간 초성으로도 상품이 나와요. 두 상품을 안내대로 다시 등록하세요.")
        return "ㄴㅌㅂ은 1번을 찾고, 중간인 ㄱㅊㄷ은 0건이에요."
    if step == "synonym-index":
        search_analyzer = mapping("shop-v2").get("name", {}).get("search_analyzer")
        if not search_analyzer:
            raise RuntimeError("name에 search_analyzer가 없어요. shop-v2를 지우고 다시 만드세요.")
        status, body = _es(port, "POST", "/shop-v2/_analyze", {"analyzer": search_analyzer, "text": "랩탑"})
        tokens = {t["token"] for t in body.get("tokens", [])} if status == 200 else set()
        if not {"랩탑", "노트북"} <= tokens:
            raise RuntimeError(f"랩탑이 {sorted(tokens)}로만 풀려요. synonyms 줄을 확인하고 다시 만드세요.")
        return "검색어 랩탑이 랩탑과 노트북 두 낱말로 풀려요."
    if step == "copy-products":
        _need(port, "shop-v2", 1, name=NOTEBOOK, initials="ㄴㅌㅂㄱㅊㄷ")
        _need(port, "shop-v2", 2, name="마우스", initials="ㅁㅇㅅ")
        return "두 상품이 shop-v2로 복사됐어요. shop의 원본도 확인해 보세요."
    if step == "synonym-search":
        query, value = _query_file(work, "search-synonym.json", "match", "name")
        if value != "랩탑":
            raise RuntimeError("검색어를 랩탑으로 되돌리고 저장하세요.")
        _need(port, "shop-v2", 3, name="게이밍 노트북", initials="ㄱㅇㅁㄴㅌㅂ")
        found = _hits(port, "shop-v2", query, {"1", "3"})
        if found != {"1", "3"}:
            raise RuntimeError(f"랩탑으로 찾은 번호가 {sorted(found)}예요. 상품 복사와 3번 등록을 다시 확인하세요.")
        if _hits(port, "shop", query):
            raise RuntimeError("동의어가 없어야 할 shop에서도 찾았어요. shop을 안내대로 다시 만드세요.")
        return "같은 랩탑인데 shop은 0건, 동의어가 있는 shop-v2는 1번과 3번을 찾았어요."
    raise RuntimeError("알 수 없는 스텝이에요.")


# ---------------------------------------------------------------- 스프링 통합 테스트

KAFKA_TEST = """\
package com.example.practice.order;

import java.time.Duration;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.function.BooleanSupplier;

import org.apache.kafka.clients.admin.AdminClient;
import org.apache.kafka.clients.consumer.ConsumerConfig;
import org.apache.kafka.clients.consumer.KafkaConsumer;
import org.apache.kafka.common.TopicPartition;
import org.apache.kafka.common.errors.GroupIdNotFoundException;
import org.apache.kafka.common.serialization.StringDeserializer;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.kafka.config.KafkaListenerEndpointRegistry;
import org.springframework.kafka.core.KafkaAdmin;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.test.context.ActiveProfiles;

import com.example.practice.PracticeApplication;
import com.example.practice.PracticeNames;

@SpringBootTest(classes = PracticeApplication.class)
@ActiveProfiles("order")
class MqCheckTest {

    @Autowired KafkaAdmin kafkaAdmin;
    @Autowired KafkaTemplate<String, String> template;
    @Autowired PracticeNames names;
    @Autowired OrderProducer producer;
    @Autowired OrderListeners listeners;
    @Autowired KafkaListenerEndpointRegistry registry;

    static void need(boolean ok, String message) {
        if (!ok) {
            throw new AssertionError("MQ:" + message);
        }
    }

    static boolean await(int seconds, BooleanSupplier done) throws Exception {
        long end = System.nanoTime() + TimeUnit.SECONDS.toNanos(seconds);
        while (System.nanoTime() < end) {
            if (done.getAsBoolean()) {
                return true;
            }
            Thread.sleep(300);
        }
        return done.getAsBoolean();
    }

    AdminClient admin() {
        return AdminClient.create(new HashMap<>(kafkaAdmin.getConfigurationProperties()));
    }

    KafkaConsumer<String, String> reader() {
        Map<String, Object> config = new HashMap<>();
        config.put(ConsumerConfig.BOOTSTRAP_SERVERS_CONFIG, System.getenv("MQ_ADDRESS"));
        config.put(ConsumerConfig.KEY_DESERIALIZER_CLASS_CONFIG, StringDeserializer.class);
        config.put(ConsumerConfig.VALUE_DESERIALIZER_CLASS_CONFIG, StringDeserializer.class);
        config.put(ConsumerConfig.ENABLE_AUTO_COMMIT_CONFIG, false);
        return new KafkaConsumer<>(config);
    }

    static String order() {
        return "mq-" + UUID.randomUUID();
    }

    // 이 테스트가 만든 임의 이름의 토픽만 지워요.
    @AfterEach
    void clean() {
        try (AdminClient admin = admin()) {
            registry.stop();
            admin.deleteTopics(List.of(names.getOrderTopic())).all().get(20, TimeUnit.SECONDS);
        } catch (Exception ignored) {
            // 이미 지워졌으면 그대로 끝내요.
        }
    }

    @Test
    void check() throws Exception {
@BODY@
    }
}
"""

KAFKA_BODY = {
    "connect-config": """\
        try (AdminClient admin = admin()) {
            need(!admin.describeCluster().nodes().get(20, TimeUnit.SECONDS).isEmpty(), "Kafka 노드를 찾지 못했어요.");
            need(admin.listTopics().names().get(20, TimeUnit.SECONDS).contains(names.getOrderTopic()),
                    "앱이 시작할 때 토픽을 만들지 못했어요. 서버 주소를 확인하세요.");
        }""",
    "send-order": """\
        String sent = order();
        try (KafkaConsumer<String, String> reader = reader()) {
            List<TopicPartition> partitions = new ArrayList<>();
            reader.partitionsFor(names.getOrderTopic()).forEach(p -> partitions.add(new TopicPartition(p.topic(), p.partition())));
            producer.send(sent);
            // send가 끝난 바로 그 순간의 보관 건수예요.
            long stored = reader.endOffsets(partitions).values().stream().mapToLong(Long::longValue).sum();
            need(stored > 0, "send가 끝났는데 보관된 주문이 없어요. 보내는 줄과 .get()을 확인하세요.");
            reader.assign(partitions);
            reader.seekToBeginning(partitions);
            List<String> found = new ArrayList<>();
            await(20, () -> {
                reader.poll(Duration.ofMillis(300)).forEach(r -> found.add(r.value()));
                return found.contains(sent);
            });
            need(found.equals(List.of(sent)), "보낸 주문과 토픽의 내용이 달라요. send의 두 번째 값에 order를 넣으세요.");
        }""",
    "one-partition": """\
        try (AdminClient admin = admin()) {
            int count = admin.describeTopics(List.of(names.getOrderTopic())).allTopicNames()
                    .get(20, TimeUnit.SECONDS).get(names.getOrderTopic()).partitions().size();
            need(count == 1, "앱이 만든 토픽의 파티션이 " + count + "개예요. partitions 값을 1로 바꾸세요.");
        }""",
    "receive-order": """\
        need(!registry.getListenerContainers().isEmpty(), "구독자가 없어요. onDelivery 위에 @KafkaListener를 붙이세요.");
        String sent = order();
        // 구독자가 자리를 잡는 때에 상관없이 받을 수 있게 되풀이해 보내요.
        for (int i = 0; i < 40 && !listeners.delivered.contains(sent); i++) {
            template.send(names.getOrderTopic(), sent).get(20, TimeUnit.SECONDS);
            Thread.sleep(700);
        }
        need(listeners.delivered.contains(sent), "onDelivery가 주문을 받지 못했어요. topics와 메서드 위치를 확인하세요.");""",
    "read-from-start": """\
        need(!registry.getListenerContainers().isEmpty(), "구독자가 없어요. 주문 받기 스텝부터 확인하세요.");
        // 구독자를 멈춘 사이에 먼저 보내요.
        registry.getListenerContainers().forEach(c -> c.stop());
        // 스프링은 latest일 때 구독하자마자 위치를 저장해요. 지워서 처음 온 그룹으로 만들어요.
        try (AdminClient admin = admin()) {
            for (String group : List.of(names.getDeliveryGroup(), names.getStatsGroup())) {
                need(await(30, () -> {
                    try {
                        admin.deleteConsumerGroups(List.of(group)).all().get(10, TimeUnit.SECONDS);
                        return true;
                    } catch (ExecutionException e) {
                        return e.getCause() instanceof GroupIdNotFoundException;
                    } catch (Exception e) {
                        return false;
                    }
                }), "검사용 그룹을 비우지 못했어요. 잠시 뒤 다시 확인하세요.");
            }
        }
        String early = order();
        template.send(names.getOrderTopic(), early).get(20, TimeUnit.SECONDS);
        registry.getListenerContainers().forEach(c -> c.start());
        need(await(25, () -> listeners.delivered.contains(early)),
                "구독자보다 먼저 온 주문을 놓쳤어요. auto-offset-reset: earliest와 들여쓰기를 확인하세요.");""",
    "two-groups": """\
        List<String> sent = List.of(order(), order(), order());
        for (String one : sent) {
            template.send(names.getOrderTopic(), one).get(20, TimeUnit.SECONDS);
        }
        need(await(30, () -> listeners.delivered.containsAll(sent)), "배송 그룹이 세 주문을 다 받지 못했어요.");
        need(await(15, () -> listeners.counted.containsAll(sent)),
                "통계 그룹이 세 주문을 다 받지 못했어요. 두 메서드의 groupId가 서로 다른지 확인하세요.");
        try (AdminClient admin = admin()) {
            for (String group : List.of(names.getDeliveryGroup(), names.getStatsGroup())) {
                boolean saved = await(20, () -> {
                    try {
                        return admin.listConsumerGroupOffsets(group).partitionsToOffsetAndMetadata()
                                .get(10, TimeUnit.SECONDS).values().stream()
                                .filter(o -> o != null).mapToLong(o -> o.offset()).sum() == 3;
                    } catch (Exception e) {
                        return false;
                    }
                });
                need(saved, group + " 그룹의 저장 위치가 3이 아니에요. groupId를 확인하세요.");
            }
        }""",
    # 이 스텝에서는 OrderDemo가 앱 시작과 함께 이미 실행됐어요.
    "third-order": """\
        List<String> want = List.of("A", "B", "C");
        need(listeners.delivered.equals(want), "배송 그룹이 받은 주문이 " + listeners.delivered + "예요. C 전송과 기다리는 건수 3을 확인하세요.");
        need(listeners.counted.equals(want), "통계 그룹이 받은 주문이 " + listeners.counted + "예요. 기다리는 건수를 둘 다 3으로 바꾸세요.");
        try (AdminClient admin = admin()) {
            need(await(20, () -> {
                try {
                    return !admin.listTopics().names().get(10, TimeUnit.SECONDS).contains(names.getOrderTopic());
                } catch (Exception e) {
                    return false;
                }
            }), "실행이 끝났는데 임시 토픽이 남았어요. OrderDemo의 정리 코드를 되돌리세요.");
        }""",
}

KAFKA_PASS = {
    "connect-config": "실제 앱이 내 Kafka에 연결해 토픽을 만들었어요.",
    "send-order": "OrderProducer가 보낸 임의 주문을 토픽에서 직접 읽었어요.",
    "one-partition": "앱이 만든 실제 토픽의 파티션이 1개예요.",
    "receive-order": "@KafkaListener가 방금 보낸 임의 주문을 실제로 받았어요.",
    "read-from-start": "구독자를 켜기 전에 보낸 주문까지 받았어요.",
    "two-groups": "두 그룹이 세 주문을 각각 받았고, 저장 위치도 각각 3이에요.",
    "third-order": "앱 전체를 실행했더니 두 그룹 모두 A, B, C를 받았어요. 임시 토픽도 지워졌어요.",
}

INITIALS_TEST = """\
package com.example.practice.search;

import org.junit.jupiter.api.Test;

class MqCheckTest {

    static void same(String input, String want) {
        String got = Initials.extract(input);
        if (!want.equals(got)) {
            throw new AssertionError("MQ:" + input + "의 결과가 " + got + "예요. 초성 번호를 구하는 줄을 확인하세요.");
        }
    }

    @Test
    void check() {
        same("노트북 거치대", "ㄴㅌㅂㄱㅊㄷ");
        same("마우스", "ㅁㅇㅅ");
        same("가힣", "ㄱㅎ");
        same("USB 허브", "USBㅎㅂ");
    }
}
"""

ES_TEST = """\
package com.example.practice.search;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.data.elasticsearch.core.ElasticsearchOperations;
import org.springframework.data.elasticsearch.core.IndexOperations;
import org.springframework.test.context.ActiveProfiles;

import com.example.practice.PracticeApplication;
import com.example.practice.PracticeNames;

@SpringBootTest(classes = PracticeApplication.class)
@ActiveProfiles("search")
class MqCheckTest {

    @Autowired ElasticsearchOperations operations;
    @Autowired ProductSearch productSearch;
    @Autowired PracticeNames names;

    static void need(boolean ok, String message) {
        if (!ok) {
            throw new AssertionError("MQ:" + message);
        }
    }

    // 실행마다 이름이 다른 임시 인덱스예요.
    IndexOperations fresh() {
        IndexOperations index = operations.indexOps(Product.class);
        need(index.createWithMapping(), "설정과 매핑으로 인덱스를 만들지 못했어요.");
        operations.save(new Product("1", "노트북 거치대"));
        operations.save(new Product("2", "마우스"));
        index.refresh();
        return index;
    }

    void finds(String input, String... want) {
        List<String> got = productSearch.search(input).stream().map(Product::getId).sorted().toList();
        need(got.equals(List.of(want)), input + "로 찾은 번호가 " + got + "예요. " + List.of(want) + "가 나와야 해요.");
    }

    @AfterEach
    void clean() {
        IndexOperations index = operations.indexOps(Product.class);
        if (index.exists()) {
            index.delete();
        }
    }

    @Test
    void check() throws Exception {
@BODY@
    }
@EXTRA@}
"""

ES_BODY = {
    "connect-config": """\
        String cluster = operations.cluster().health().getClusterName();
        need(System.getenv("MQ_CLUSTER").equals(cluster), "앱이 다른 검색 서버에 연결됐어요. uris를 확인하세요.");""",
    "save-initials": """\
        fresh();
        operations.save(new Product("3", "무선 키보드"));
        String first = operations.get("1", Product.class).getInitials();
        String third = operations.get("3", Product.class).getInitials();
        need("ㄴㅌㅂㄱㅊㄷ".equals(first), "저장된 1번의 초성이 ‘" + first + "’예요. Product 생성자를 확인하세요.");
        need("ㅁㅅㅋㅂㄷ".equals(third), "저장된 다른 상품의 초성이 ‘" + third + "’예요. name을 넘기는지 확인하세요.");""",
    "keyword-field": """\
        Map<?, ?> fields = (Map<?, ?>) fresh().getMapping().get("properties");
        Object kind = ((Map<?, ?>) fields.get("initials")).get("type");
        need("keyword".equals(kind), "실제 인덱스의 initials가 " + kind + "예요. keyword로 바꾸세요.");
        need("text".equals(((Map<?, ?>) fields.get("name")).get("type")), "name은 text로 되돌리세요.");""",
    "name-search": """\
        fresh();
        finds("노트북", "1");
        finds("거치대", "1");
        finds("마우스", "2");
        finds("키보드");""",
    "initials-search": """\
        fresh();
        finds("ㄴㅌㅂ", "1");
        finds("ㅁㅇㅅ", "2");
        finds("ㄱㅊㄷ");
        finds("노트북", "1");""",
    "synonyms": """\
        fresh();
        finds("랩탑", "1");
        finds("노트북", "1");
        finds("마우스", "2");
        finds("ㄴㅌㅂ", "1");""",
    # SearchDemo를 한 번 더 실행하면서 실제 검색 결과를 받아 적어요.
    "third-product": """\
        Recorder recorder = new Recorder(operations);
        new SearchDemo(operations, recorder, names).run();
        List<String> found = recorder.found.get("ㅋㅂㄷ");
        need(found != null, "SearchDemo가 ㅋㅂㄷ을 검색하지 않았어요. 검색어 목록에 넣으세요.");
        need(found.equals(List.of("키보드")), "ㅋㅂㄷ으로 찾은 상품이 " + found + "예요. 3번 키보드를 저장하세요.");
        need(List.of("노트북 거치대").equals(recorder.found.get("랩탑")), "랩탑 검색이 깨졌어요. 원래 검색어도 남겨 두세요.");
        need(!operations.indexOps(Product.class).exists(), "실행이 끝났는데 임시 인덱스가 남았어요. 정리 코드를 되돌리세요.");""",
}

ES_EXTRA = {
    "third-product": """
    static class Recorder extends ProductSearch {
        final Map<String, List<String>> found = new HashMap<>();

        Recorder(ElasticsearchOperations operations) {
            super(operations);
        }

        @Override
        public List<Product> search(String input) {
            List<Product> result = super.search(input);
            found.put(input, result.stream().map(Product::getName).toList());
            return result;
        }
    }
""",
}

ES_PASS = {
    "connect-config": "실제 앱이 토큰이 맞는 내 검색 서버에 연결됐어요.",
    "initials-function": "내 함수가 네 가지 이름의 초성을 모두 맞게 바꿨어요.",
    "save-initials": "서버에 저장했다가 다시 읽은 두 상품에 초성이 들어 있어요.",
    "keyword-field": "앱이 만든 실제 인덱스에서 initials가 keyword예요.",
    "name-search": "실제 서버에서 이름의 낱말로 맞는 상품만 찾았어요.",
    "initials-search": "초성은 앞부분으로, 일반어는 이름으로 찾았어요.",
    "synonyms": "실제 검색에서 랩탑이 노트북 거치대를 찾았어요.",
    "third-product": "앱 전체가 ㅋㅂㄷ으로 키보드를 찾고 임시 인덱스도 지웠어요.",
}


def _address(work, setting, allowed):
    """앱을 켜기 전에 주소부터 봐요. 다른 서버의 데이터를 건드리지 않기 위해서예요."""
    text = _read_file(work, RES + "application.yml")
    if re.search(r"^\s*(---|\.\.\.)", text, re.M) or re.search(r"^\s*[\w.\"'-]*import[\"']?\s*:", text, re.M):
        raise RuntimeError("application.yml에는 안내한 설정만 남기세요. 다른 설정 가져오기는 쓰지 않아요.")
    lines = [line for line in text.splitlines() if setting in line and not line.lstrip().startswith("#")]
    match = re.fullmatch(rf"\s*{setting}:\s*(\S+?)/?\s*(#.*)?", lines[0]) if len(lines) == 1 else None
    if not match:
        raise RuntimeError(f"application.yml에 {setting} 줄이 정확히 하나 있어야 해요.")
    if match[1].strip("\"'") not in allowed:
        raise RuntimeError(f"{setting}의 주소가 내 서버와 달라요. .env의 LAB_PORT 숫자를 넣고 저장하세요.")


def _java_ready(work):
    mvn = _find("mvn", work, "Maven을 설치하고 터미널을 다시 여세요.")
    code, out, err = _run([mvn, "-v"], 60)
    match = re.search(r"Java version: (\d+)", out)
    if code or not match:
        raise RuntimeError("Maven이 Java를 찾지 못했어요. JAVA_HOME과 JDK 설치를 확인하세요.\n" + err.strip()[-300:])
    if int(match[1]) < 21:
        raise RuntimeError(f"Maven이 Java {match[1]}을 써요. JDK 21 이상을 JAVA_HOME으로 지정하세요.")
    return mvn, match[1]


def _build_first(work):
    _, version = _java_ready(work)
    built = work / "target/classes/com/example/practice/PracticeApplication.class"
    if not built.is_file() or built.read_bytes()[:4] != b"\xca\xfe\xba\xbe":
        raise RuntimeError("컴파일한 클래스가 없어요. pom.xml이 있는 폴더에서 mvn compile을 실행하세요.")
    return f"Java {version}로 컴파일했어요. target에 PracticeApplication.class가 있어요."


def _build_error(root, output):
    """Maven 결과에서 초보자에게 필요한 줄만 골라요."""
    for report in sorted((root / "target/surefire-reports").glob("TEST-*.xml")):
        try:
            tree = ET.parse(report)
        except (ET.ParseError, OSError):
            continue
        for problem in tree.iter():
            if problem.tag not in ("failure", "error"):
                continue
            detail = (problem.get("message") or "") + "\n" + (problem.text or "")
            ours = re.search(r"MQ:([^\r\n]+)", detail)
            if ours:
                return ours[1]
            causes = re.findall(r"Caused by: ([^\r\n]+)", detail)
            return "앱을 실행하다 오류가 났어요.\n" + (causes[-1] if causes else detail.strip())[:500]
    errors = re.findall(r"^\[ERROR\] .*?([^/\\]+\.java):\[(\d+),\d+\] ([^\r\n]+)", output, re.M)
    if errors:
        rows = [f"{name} {line}번째 줄: {text}" for name, line, text in dict.fromkeys(errors)]
        return "컴파일되지 않아요. 괄호·세미콜론·이름을 확인하세요.\n" + "\n".join(rows[:5])
    lines = [line for line in output.splitlines() if line.startswith("[ERROR]")]
    return "Maven 빌드가 실패했어요. 인터넷 연결과 아래 내용을 확인하세요.\n" + "\n".join(lines[:4])[:600]


def _integration(key, step, work, token, source, demo=False, port=None):
    mvn, _ = _java_ready(work)
    learner = LEARNER[key] + ([DEMO[key]] if demo else [])
    texts = {rel: _read_file(work, rel) for rel in learner}
    root = Path(tempfile.mkdtemp(prefix="mq-live-")).resolve()
    try:
        for rel in TRUSTED:
            _write(root / rel, _example(rel))
        for rel, text in texts.items():
            _write(root / rel, text)
        package = "order" if key == "spring-kafka" else "search"
        _write(root / TEST / package / "MqCheckTest.java", source)
        env = _env()
        env["MQ_CLUSTER"] = f"mq-{token}"
        env["MQ_ADDRESS"] = f"127.0.0.1:{port}"
        # 처음에는 라이브러리를 내려받을 수 있어 넉넉히 기다려요.
        code, out, err = _run([mvn, "-B", "-ntp", "-Dtest=MqCheckTest", "test"], 420, cwd=root, env=env)
        if code:
            raise RuntimeError(_build_error(root, out + "\n" + err))
        # 종료 코드만 믿지 않아요. 테스트가 정말 한 개 통과했는지 봐요.
        reports = list((root / "target/surefire-reports").glob("TEST-*.MqCheckTest.xml"))
        suite = ET.parse(reports[0]).getroot() if len(reports) == 1 else None
        if suite is None or suite.get("tests") != "1" or any(
            suite.get(name, "0") != "0" for name in ("failures", "errors", "skipped")
        ):
            raise RuntimeError("통합 테스트가 끝까지 실행되지 않았어요. 추가한 코드를 확인하고 다시 시도하세요.")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _spring_kafka(step, work, token):
    if step not in KAFKA_BODY:
        raise RuntimeError("알 수 없는 스텝이에요.")
    _, _, port, _ = _server("spring-kafka", work, token)
    _address(work, "bootstrap-servers", {f"127.0.0.1:{port}", f"localhost:{port}"})
    source = KAFKA_TEST.replace("@BODY@", KAFKA_BODY[step])
    _integration("spring-kafka", step, work, token, source, demo=step == "third-order", port=port)
    return KAFKA_PASS[step]


def _spring_es(step, work, token):
    key = "spring-elasticsearch"
    if step == "initials-function":
        _integration(key, step, work, token, INITIALS_TEST)
        return ES_PASS[step]
    if step not in ES_BODY:
        raise RuntimeError("알 수 없는 스텝이에요.")
    _, _, port, _ = _server(key, work, token)
    _es_ready(port, token)
    _address(work, "uris", {f"http://127.0.0.1:{port}", f"http://localhost:{port}"})
    source = ES_TEST.replace("@BODY@", ES_BODY[step]).replace("@EXTRA@", ES_EXTRA.get(step, ""))
    _integration(key, step, work, token, source, demo=step == "third-product", port=port)
    return ES_PASS[step]


def validate_observation(path, cid, started_at, port):
    retry = " MQ 터미널에서 docker compose ps를 다시 실행하세요."
    if not path.is_file():
        raise RuntimeError("이 터미널에서 서버를 아직 조회하지 않았어요." + retry)
    try:
        if path.is_symlink() or path.stat().st_size > 4096:
            raise ValueError
        data = json.loads(path.read_bytes())
        if not isinstance(data, dict) or not {"id", "started", "healthy", "port"} <= data.keys():
            raise ValueError
    except (ValueError, OSError):
        raise RuntimeError("조회 기록을 읽지 못했어요." + retry) from None
    if data["id"] != cid:
        raise RuntimeError("조회한 서버와 현재 실습 서버가 달라요." + retry)
    if data["started"] != started_at:
        raise RuntimeError("조회 뒤 서버가 다시 시작됐어요." + retry)
    if data["port"] != port:
        raise RuntimeError("연결 포트가 달라졌어요." + retry)
    if data["healthy"] is not True:
        raise RuntimeError("조회할 때 아직 healthy 상태가 아니었어요." + retry)


def check(key, step, work, token):
    work = _validate(key, work, token)
    try:
        if step == "start-server":
            evidence = _start_server(key, work, token)
            _, cid, port, info = _server(key, work, token)
            validate_observation(Path(os.environ.get("MQ_OBSERVATION", "")), cid, info["State"]["StartedAt"], port)
            return evidence
        if step == "cleanup":
            return _cleanup(key, work, token)
        if step == "build-first" and key in LEARNER:
            return _build_first(work)
        return {
            "kafka-basics": _kafka_basics,
            "spring-kafka": _spring_kafka,
            "elasticsearch-basics": _es_basics,
            "spring-elasticsearch": _spring_es,
        }[key](step, work, token)
    except (OSError, KeyError, TypeError, ValueError, subprocess.SubprocessError) as error:
        raise RuntimeError(f"상태를 읽다가 멈췄어요. 잠시 뒤 다시 확인하세요. ({error})") from error
