"""네 수업의 모든 스텝을 실제로 검증해요. 관리자용이에요.

    python prove.py --static              Docker·Maven 없이 자료와 준비물만 확인
    python prove.py                       네 수업 모두 실제 실행
    python prove.py kafka-basics          고른 수업만 실행
    python prove.py --keep kafka-basics   실패를 살펴보게 작업 폴더를 남김(서버는 지움)

스텝마다 「하기 전에는 실패 → 안내대로 하면 성공」을 확인해요.
명령과 코드는 수업 JSON의 안내에서 꺼내 써요. 안내가 틀리면 여기서 실패해요.
"""

import argparse
import json
import os
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as judge  # noqa: E402

HERE = Path(__file__).resolve().parent
ORDER = judge.JAVA + "order/"
SEARCH = judge.JAVA + "search/"
YML = judge.RES + "application.yml"
SETTINGS = judge.RES + "es/product-settings.json"
MAPPING = judge.RES + "es/product-mapping.json"


class Lab:
    def __init__(self, key, work, token):
        self.key, self.work, self.token = key, work, token
        self.steps = json.loads((HERE / f"{key}.json").read_text(encoding="utf-8"))
        self.guides = {step["id"]: step["guide"] for step in self.steps}
        self.step = None
        self.port = None

    # ---- 안내에서 꺼내기

    def block(self, prefix, nth=0):
        """네 칸 들여 쓴 안내 묶음 중 prefix로 시작하는 것이에요."""
        blocks, current = [], []
        for line in self.guides[self.step].split("\n") + [""]:
            if line.startswith("    "):
                current.append(line[4:])
            elif current:
                blocks.append("\n".join(current))
                current = []
        found = [b for b in blocks if b.lstrip().startswith(prefix)]
        assert len(found) > nth, f"{self.key}/{self.step} 안내에 ‘{prefix}’로 시작하는 내용이 없어요"
        return found[nth]

    def after(self, command):
        """편집 경로 바로 다음에 나오는 파일 내용이에요."""
        guide = self.guides[self.step]
        assert guide.count(command + "\n") == 1, f"{self.key}/{self.step} 안내에 ‘{command}’가 하나 있어야 해요"
        rest = guide.split(command + "\n", 1)[1].split("\n")
        lines = []
        for line in rest:
            if line.startswith("    "):
                lines.append(line[4:])
            elif lines:
                break
        return "\n".join(lines) + "\n"

    # ---- 학습자 대신 실행하기

    def run(self, prefix, typed=None, nth=0, ok=True):
        line = self.block(prefix, nth)
        assert "\n" not in line, f"명령은 한 줄이어야 해요: {line}"
        args = shlex.split(line.replace("$es", f"http://127.0.0.1:{self.port}"))
        if args[0].startswith("./kafka-"):
            args = ["docker", "compose", "exec", "-T", "-w", "/opt/kafka/bin", "kafka", *args]
        exe = shutil.which(args[0]) or shutil.which(args[0].removesuffix(".exe"))
        assert exe, f"{args[0]} 명령이 없어요"
        env = {k: v for k, v in os.environ.items() if k.upper() not in ("DOCKER_HOST", "LAB_PORT")}
        env["DOCKER_CONTEXT"] = judge.CONTEXT
        print(f"    $ {line}", flush=True)
        result = subprocess.run(
            [exe, *args[1:]], cwd=self.work, env=env, timeout=1200,
            input=(typed or "").encode("utf-8"), stdout=subprocess.PIPE, stderr=subprocess.PIPE if args[0]=="curl.exe" else subprocess.STDOUT,
        )
        text = result.stdout.decode("utf-8", "replace")
        if ok and (result.returncode or '"error" :' in text):
            raise AssertionError(f"명령 실패({result.returncode}): {line}\n{text[-3000:]}")
        return text

    def write(self, name):
        content = self.after(f"파일 편집 → {name}")
        json.loads(content)
        judge._write(self.work / name, content)

    def edit(self, rel, old, new):
        path = self.work / rel
        text = path.read_text(encoding="utf-8")
        assert text.count(old) == 1, f"{rel}에서 ‘{old}’가 {text.count(old)}번 나와요"
        judge._write(path, text.replace(old, new))

    # ---- 판정 확인하기

    def fails(self, why, step=None):
        try:
            result = judge.check(self.key, step or self.step, self.work, self.token)
        except RuntimeError as error:
            first = str(error).splitlines()[0]
            assert "상태를 읽다가 멈췄어요" not in first, f"판정 오류예요: {error}"
            print(f"    실패 확인({why}): {first}", flush=True)
            return str(error)
        raise AssertionError(f"{self.key}/{self.step}: {why}인데 통과했어요 → {result}")

    def passes(self):
        result = judge.check(self.key, self.step, self.work, self.token)
        assert isinstance(result, str) and result, "성공 근거가 비어 있어요"
        print(f"    통과: {result}", flush=True)


# ---------------------------------------------------------------- 공통 동작


def start(lab):
    subprocess.run(["docker","--context",judge.CONTEXT,"compose","up","-d","--wait"],cwd=lab.work,check=True)
    lab.fails("서버만 켜짐", "start-server")
    import observe
    receipt = lab.work / ".proof.json"
    os.environ["MQ_OBSERVATION"] = str(receipt)
    previous = Path.cwd()
    try:
        os.chdir(lab.work)
        observe.observe(shutil.which("docker"), lab.work, receipt)
    finally:
        os.chdir(previous)
    lab.port = int((lab.work / ".env").read_text(encoding="utf-8").strip().split("=")[1])
    # 토큰이 다르면 켜져 있는 서버라도 거절해야 해요.
    other = "0" * 10 if lab.token != "0" * 10 else "1" * 10
    try:
        judge.check(lab.key, "start-server", lab.work, other)
    except RuntimeError:
        return
    raise AssertionError("다른 토큰인데 통과했어요")


def clean(lab):
    lab.run("docker compose down")


def build(lab):
    lab.run("mvn compile")


# ---------------------------------------------------------------- Kafka 기초

PRODUCE = "./kafka-console-producer.sh"
CONSUME = "./kafka-console-consumer.sh"
GROUPS = "./kafka-consumer-groups.sh"


def k_topic(lab):
    lab.run("./kafka-topics.sh")
    assert "PartitionCount: 1" in lab.run("./kafka-topics.sh", nth=1)


def k_send(lab):
    lab.run(PRODUCE, "A\n")
    for _ in range(2):
        assert "A" in lab.run(CONSUME).split()


def k_group(lab):
    assert "A" in lab.run(CONSUME).split()
    lab.run(GROUPS)


def k_resume(lab):
    lab.run(PRODUCE, "B\n")
    lab.fails("B를 보내기만 한 상태")
    words = lab.run(CONSUME).split()
    assert "B" in words and "A" not in words, words
    lab.run(GROUPS)


def k_second(lab):
    words = lab.run(CONSUME).split()
    assert "A" in words and "B" in words, words
    lab.run(GROUPS)
    lab.run(GROUPS, nth=1)


def k_lag(lab):
    lab.run(PRODUCE, "C\n")
    assert "LAG" in lab.run(GROUPS)


def k_catch(lab):
    assert "C" in lab.run(CONSUME).split()
    lab.run(GROUPS)
    lab.run(GROUPS, nth=1)


def k_rewind(lab):
    lab.run(GROUPS)
    lab.fails("--dry-run만 실행한 상태")
    lab.run(GROUPS, nth=1)
    lab.run(GROUPS, nth=2)


def k_again(lab):
    text = lab.run(CONSUME)
    assert re.findall(r"Offset:(\d+)\t(\w)", text) == [("0", "A"), ("1", "B"), ("2", "C")], text
    lab.run(GROUPS)


def k_key(lab):
    lab.run("./kafka-topics.sh")
    lab.fails("토픽이 빈 상태")
    lab.run(PRODUCE, "kim:pay\nlee:pay\nkim:ship\n")
    text = lab.run(CONSUME)
    places = re.findall(r"Partition:(\d+)\tkim\t(\w+)", text)
    assert [v for _, v in places] == ["pay", "ship"] and len({p for p, _ in places}) == 1, text


# ---------------------------------------------------------------- Elasticsearch 기초

PUT = "curl.exe -X PUT"
POST = "curl.exe -X POST"


def total(text):
    return json.loads(text)["hits"]["total"]["value"]


def refresh(lab, index):
    # 학습자는 결과를 다시 보면 돼요. 자동 검증은 기다리지 않고 바로 반영해요.
    subprocess.run(
        [shutil.which("curl"), "-fsS", "-X", "POST", f"http://127.0.0.1:{lab.port}/{index}/_refresh"],
        check=True, timeout=30, stdout=subprocess.DEVNULL,
    )


def put_product(number):
    def action(lab):
        lab.write(f"product-{number}.json")
        lab.run(PUT)
    return action


def e_update(lab):
    lab.write("product-2.json")
    lab.fails("파일만 저장한 상태")
    assert json.loads(lab.run(PUT))["result"] == "updated"


def e_match(lab):
    refresh(lab, "products")
    lab.write("search-match.json")
    assert total(lab.run(POST)) == 1


def e_term(lab):
    lab.write("search-term.json")
    good = (lab.work / "search-term.json").read_text(encoding="utf-8")
    judge._write(lab.work / "search-term.json", good.replace('"term"', '"match"'))
    lab.fails("term 대신 match를 쓴 상태")
    judge._write(lab.work / "search-term.json", good.replace("노트북 거치대", "노트북"))
    lab.fails("한 낱말만 넣은 상태")
    judge._write(lab.work / "search-term.json", good)
    assert total(lab.run(POST)) == 0
    lab.write("analyze-name.json")
    tokens = [t["token"] for t in json.loads(lab.run(POST, nth=1))["tokens"]]
    assert tokens == ["노트북", "거치대"], tokens


def e_shop(lab):
    lab.write("shop.json")
    lab.run(PUT)
    lab.run('curl.exe "$es/shop/_mapping')


def e_initials(lab):
    lab.write("shop-1.json")
    lab.run(PUT)
    lab.fails("1번만 등록한 상태")
    lab.write("shop-2.json")
    lab.run(PUT, nth=1)
    refresh(lab, "shop")
    assert total(lab.run('curl.exe "$es/shop/_search')) == 2


def e_prefix(lab):
    lab.write("search-initials.json")
    path = lab.work / "search-initials.json"
    good = path.read_text(encoding="utf-8")
    assert total(lab.run(POST)) == 1
    judge._write(path, good.replace("ㄴㅌㅂ", "ㄱㅊㄷ"))
    assert total(lab.run(POST)) == 0
    lab.fails("검색어를 ㄱㅊㄷ으로 둔 상태")
    judge._write(path, good)


def e_synonym(lab):
    lab.write("search-synonym.json")
    assert total(lab.run(POST)) == 0
    lab.write("shop-v2.json")
    lab.run(PUT)
    lab.write("analyze-synonym.json")
    tokens = {t["token"] for t in json.loads(lab.run(POST, nth=1))["tokens"]}
    assert tokens == {"노트북", "랩탑"}, tokens


def e_copy(lab):
    assert json.loads(lab.run('curl.exe "$es/shop-v2/_count'))["count"] == 0
    lab.write("copy.json")
    lab.run(POST)
    assert json.loads(lab.run('curl.exe "$es/shop-v2/_count', nth=1))["count"] == 2


def e_compare(lab):
    assert total(lab.run(POST)) == 0
    assert total(lab.run(POST, nth=1)) == 1
    lab.write("shop-3.json")
    lab.run(PUT)
    refresh(lab, "shop-v2")
    assert total(lab.run(POST, nth=1)) == 2


# ---------------------------------------------------------------- 스프링 Kafka


def app(lab, *expected, nth=0):
    text = lab.run("mvn spring-boot:run", nth=nth)
    # 콘솔의 한글 코드페이지와 상관없는 ASCII만 비교해요.
    for part in expected:
        assert part in text, f"출력에 ‘{part}’가 없어요\n{text[-3000:]}"
    return text


def connect(lab, line):
    old = lab.block(line)
    assert old.endswith(":1")
    lab.edit(YML, old, old[:-1] + str(lab.port))
    app(lab, "practice-")


def s_connect(lab):
    connect(lab, "bootstrap-servers")


def s_send(lab):
    path = ORDER + "OrderProducer.java"
    old = 'log.info("[아직] 주문={} 보내는 코드가 없어요", order);'
    new = lab.block("RecordMetadata")
    lab.edit(path, old, "kafkaTemplate.send(names.getOrderTopic(), \"고정\");")
    lab.fails("받은 주문 대신 고정된 말을 보낸 상태")
    lab.edit(path, "kafkaTemplate.send(names.getOrderTopic(), \"고정\");", new)
    app(lab)


def s_partition(lab):
    lab.edit(ORDER + "OrderTopicConfig.java", lab.block(".partitions(3)"), lab.block(".partitions(1)"))
    app(lab)


def s_receive(lab):
    line = lab.block("@KafkaListener")
    lab.edit(ORDER + "OrderListeners.java", "    public void onDelivery", f"    {line}\n    public void onDelivery")
    app(lab)


def s_earliest(lab):
    address = f"    bootstrap-servers: 127.0.0.1:{lab.port}\n"
    lab.edit(YML, address, address + lab.block("consumer:") + "\n")
    app(lab)


def s_groups(lab):
    path = ORDER + "OrderListeners.java"
    right = lab.block("@KafkaListener")
    wrong = right.replace("statsGroup", "deliveryGroup")
    assert right != wrong
    lab.edit(path, "    public void onStats", f"    {wrong}\n    public void onStats")
    lab.fails("두 메서드가 같은 그룹인 상태")
    lab.edit(path, f"    {wrong}\n    public void onStats", f"    {right}\n    public void onStats")
    app(lab, "[A, B]")


def s_third(lab):
    path = ORDER + "OrderDemo.java"
    text = (lab.work / path).read_text(encoding="utf-8")
    old = next(line.strip() for line in text.splitlines() if line.strip().startswith("for (int i"))
    lab.edit(path, 'producer.send("B");', 'producer.send("B");\n        ' + lab.block("producer.send"))
    lab.edit(path, old, lab.block("for (int i"))
    app(lab, "[A, B, C]")


# ---------------------------------------------------------------- 스프링 Elasticsearch


def p_initials(lab):
    lab.run("mvn test", ok=False)
    lab.edit(SEARCH + "Initials.java", "out.append(c); // 아직 글자를 그대로 넣어요", lab.block("out.append"))
    lab.run("mvn test", nth=1)


def p_connect(lab):
    connect(lab, "uris")


def p_save(lab):
    lab.edit(SEARCH + "Product.java", 'this.initials = ""; // 아직 비어 있어요', lab.block("this.initials"))
    app(lab)


def p_keyword(lab):
    path = lab.work / MAPPING
    text = path.read_text(encoding="utf-8")
    head, tail = text.split('"initials"')
    judge._write(path, head + '"initials"' + tail.replace('"type": "text"', lab.block('"type"')))
    app(lab)


def p_name(lab):
    lab.edit(SEARCH + "ProductSearch.java", lab.block("return List.of();"), lab.block("NativeQuery query"))
    app(lab)


def p_prefix(lab):
    head = "        NativeQuery query"
    lab.edit(SEARCH + "ProductSearch.java", head, lab.block("if (Initials") + "\n" + head)
    app(lab)


def p_synonym(lab):
    judge._write(lab.work / SETTINGS, lab.block("{") + "\n")
    lab.fails("분석기만 만들고 필드에 연결하지 않은 상태")
    lab.edit(MAPPING, '"analyzer": "practice_whitespace"', lab.block('"analyzer"'))
    json.loads((lab.work / MAPPING).read_text(encoding="utf-8"))
    app(lab)


def p_third(lab):
    path = SEARCH + "SearchDemo.java"
    second = 'operations.save(new Product("2", "마우스"));'
    lab.edit(path, second, second + "\n            " + lab.block("operations.save"))
    lab.fails("검색어를 더하지 않은 상태")
    lab.edit(path, 'List.of("노트북"', "List.of(" + lab.block('"ㅋㅂㄷ"') + '"노트북"')
    app(lab)


ACTIONS = {
    "kafka-basics": {
        "start-server": start, "create-topic": k_topic, "send-first": k_send, "first-group": k_group,
        "resume-group": k_resume, "second-group": k_second, "see-lag": k_lag, "catch-up": k_catch,
        "rewind": k_rewind, "read-again": k_again, "orders-by-key": k_key, "cleanup": clean,
    },
    "elasticsearch-basics": {
        "start-server": start, "add-product": put_product(1), "add-second": put_product(2),
        "update-product": e_update, "match-search": e_match, "term-search": e_term, "create-shop": e_shop,
        "add-initials": e_initials, "initials-search": e_prefix, "synonym-index": e_synonym,
        "copy-products": e_copy, "synonym-search": e_compare, "cleanup": clean,
    },
    "spring-kafka": {
        "build-first": build, "start-server": start, "connect-config": s_connect, "send-order": s_send,
        "one-partition": s_partition, "receive-order": s_receive, "read-from-start": s_earliest,
        "two-groups": s_groups, "third-order": s_third, "cleanup": clean,
    },
    "spring-elasticsearch": {
        "build-first": build, "initials-function": p_initials, "start-server": start,
        "connect-config": p_connect, "save-initials": p_save, "keyword-field": p_keyword,
        "name-search": p_name, "initials-search": p_prefix, "synonyms": p_synonym,
        "third-product": p_third, "cleanup": clean,
    },
}


def static(key):
    """JSON 모양, 스텝과 동작의 짝, 준비물을 확인해요."""
    steps = json.loads((HERE / f"{key}.json").read_text(encoding="utf-8"))
    ids = [step["id"] for step in steps]
    assert ids == list(ACTIONS[key]), f"{key}: JSON과 검증 동작의 스텝이 달라요"
    units = [step["unit"] for step in steps]
    starts = [u for i, u in enumerate(units) if i == 0 or units[i - 1] != u]
    assert len(starts) == len(set(starts)), f"{key}: 같은 단원이 떨어져 있어요"
    for step in steps:
        assert set(step) == {"id", "unit", "title", "guide", "hint"}, step["id"]
        assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", step["id"]), step["id"]
        assert all(isinstance(v, str) and v.strip() for v in step.values()), step["id"]
        assert "\n할 일\n1. " in step["guide"], f"{key}/{step['id']}: 할 일이 없어요"
        numbers = [int(n) for n in re.findall(r"^(\d+)\. ", step["guide"], re.M)]
        assert numbers == list(range(1, len(numbers) + 1)), f"{key}/{step['id']}: 할 일 번호가 어긋나요"
    if key in judge.LEARNER:
        bodies = judge.KAFKA_BODY if key == "spring-kafka" else {**judge.ES_BODY, "initials-function": ""}
        assert set(ids) - {"build-first", "start-server", "cleanup"} == set(bodies), key
    token = secrets.token_hex(5)
    with tempfile.TemporaryDirectory(prefix="mq-prove-") as folder:
        work = Path(folder).resolve()
        judge.prepare(key, work, token)
        assert token in (work / "compose.yaml").read_text(encoding="utf-8")
        assert not list(work.rglob("*.class")) and not (work / "target").exists(), "빌드 산출물이 섞였어요"
        try:
            judge.prepare(key, work, token)
        except RuntimeError:
            pass
        else:
            raise AssertionError("비어 있지 않은 폴더를 덮어썼어요")
    print(f"{key}: 자료와 준비물 확인 완료({len(steps)}스텝)")


def prove(key, keep):
    token = secrets.token_hex(5)
    work = Path(tempfile.mkdtemp(prefix=f"mq-prove-{key}-")).resolve()
    print(f"\n== {key} ({work})", flush=True)
    lab = Lab(key, work, token)
    judge.prepare(key, work, token)
    try:
        for number, step in enumerate(lab.steps, 1):
            lab.step = step["id"]
            print(f"  [{number}/{len(lab.steps)}] {step['id']}", flush=True)
            lab.fails("하기 전")
            ACTIONS[key][step["id"]](lab)
            lab.passes()
        # 서버가 없어졌으니 서버 확인은 다시 실패해야 해요.
        lab.fails("정리한 뒤", "start-server")
    finally:
        docker = shutil.which("docker")
        if docker:
            # 이 실행의 프로젝트 이름만 지워요.
            subprocess.run(
                [docker, "--context", judge.CONTEXT, "compose", "-p", judge._project(key, token), "down", "-v"],
                cwd=work, timeout=180, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        if keep:
            print(f"  작업 폴더를 남겼어요: {work}")
        else:
            shutil.rmtree(work, ignore_errors=True)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="실행형 Kafka·Elasticsearch 수업 검증")
    parser.add_argument("keys", nargs="*", help="비우면 네 수업 모두")
    parser.add_argument("--static", action="store_true", help="Docker와 Maven을 쓰지 않아요")
    parser.add_argument("--keep", action="store_true", help="작업 폴더를 남겨요")
    options = parser.parse_args()
    unknown = set(options.keys) - set(ACTIONS)
    if unknown:
        parser.error("없는 수업이에요: " + ", ".join(sorted(unknown)))
    failed = []
    for key in options.keys or list(ACTIONS):
        try:
            static(key)
            if not options.static:
                prove(key, options.keep)
        except (AssertionError, RuntimeError, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
            failed.append(key)
            print(f"  !! {key} 실패: {type(error).__name__}: {error}", flush=True)
    print("\n실패: " + ", ".join(failed) if failed else "\n모두 확인했어요.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
