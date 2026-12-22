"""MQ 로컬 실습 채점기 (live/commerce).

MQ의 신뢰된 로컬 실행기가 이 파일을 모듈로 읽고 아래 두 함수를 불러요.

    prepare(key, work, token)        # 수업마다 한 번. 작업 폴더에 준비물만 복사해요.
    check(key, step, work, token)    # 스텝 id 하나를 실제 실행으로 판정해요.

원칙
- 학습자가 고친 gradlew, build.gradle.kts, 테스트 파일은 실행하지 않아요.
  채점할 때는 신뢰 원본(../../examples + 이 폴더의 준비물/채점 테스트)을 임시 폴더에 복사하고,
  스텝마다 허용한 학습자 소스 파일만 그 위에 덮어써요. 그다음 신뢰 원본의 Gradle 래퍼로 JUnit을 돌려요.
- 명령은 shell=False, 시간 제한을 걸어요. 원격 명령은 없어요.
- 결과는 실제 컴파일, 실제 앱 기동(H2 메모리 DB), 실제 HTTP 호출로만 판정해요.
"""
from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXAMPLES = (HERE / ".." / ".." / "examples").resolve()

TOKEN_RE = re.compile(r"^[0-9a-f]{10}$")
GRADLE_TIMEOUT = 810
MAX_LEARNER_FILE = 512 * 1024

# 예제를 복사할 때 빼는 것: 빌드 산출물, 캐시, 예제 자체 테스트(느린 통합 테스트)
SKIP_DIRS = {"build", ".gradle", ".idea", "bin", ".vscode"}
SKIP_PREFIXES = ("src/test/",)

J = "src/main/java/com/back/"
P = J + "practice/"

# 스텝 id → 학습자가 고칠 수 있는 파일(또는 "/"로 끝나는 폴더). 순서가 곧 수업 순서예요.
ORDER_PAYOUT_STEPS: list[tuple[str, list[str]]] = [
    ("op01-join-all", [P + "L01JoinAll.java"]),
    ("op02-post-count", [P + "L02PostCount.java"]),
    ("op03-comment-authors", [P + "L03CommentAuthors.java"]),
    ("op04-direct-score", [P + "L04DirectScore.java"]),
    ("op05-move-folder", [P + "l05/"]),
    ("op06-post-event", [P + "L06Writer.java", P + "L06ScoreBoard.java"]),
    ("op07-member-views", [P + "L07MemberViews.java"]),
    ("op08-member-facade", [J + "boundedContext/member/app/MemberFacade.java"]),
    ("op09-post-facade", [J + "boundedContext/post/app/PostFacade.java"]),
    ("op10-policy-number", [J + "boundedContext/member/app/MemberGetRandomSecureTipUseCase.java"]),
    ("op11-rsdata", [J + "global/rsData/RsData.java"]),
    ("op12-duplicate-join", [J + "boundedContext/member/app/MemberJoinUseCase.java"]),
    ("op13-direct-tip", [P + "L13PostTipWriter.java"]),
    ("op14-api-tip", [P + "L14PostTipWriter.java"]),
    ("op15-empty-table", [P + "L15Note.java"]),
    ("op16-replica-id", [P + "L16Replica.java"]),
    ("op17-base-member", [P + "l17/"]),
    ("op18-join-listener", [P + "L18JoinCounter.java"]),
    ("op19-full-replica", [P + "L19ReplicaFactory.java"]),
    ("op20-score-sync", [P + "L20ScoreService.java"]),
    ("op21-post-author", [P + "L21Post.java"]),
    ("op22-runner-order", [P + "L22Runners.java"]),
    ("op23-point-member", [P + "L23PointEventListener.java"]),
    ("op24-one-wallet", [P + "L24WalletQuery.java"]),
    ("op25-ledger", [P + "L25Ledger.java"]),
    ("op26-cash-facade", [P + "L26CashDepositUseCase.java", J + "boundedContext/cash/app/CashFacade.java"]),
    ("op27-created-once", [P + "L27PointSync.java"]),
    ("op28-post-batch", [P + "L28PostBatch.java"]),
    ("op29-policy-config", ["src/main/resources/application.yml"]),
    ("op30-sellers", [P + "L30Sellers.java"]),
    ("op31-post-titles", [P + "L31PostTitles.java"]),
    ("op32-product-source", [P + "L32ProductFromPost.java"]),
    ("op33-cart", [P + "L33CartService.java"]),
    ("op34-order-snapshot", [P + "L34OrderService.java"]),
    ("op35-coupled-payment", [P + "L35AdminPayment.java"]),
    ("op36-order-number", [J + "boundedContext/market/in/ApiV1OrderController.java"]),
    ("op37-config-key", [J + "shared/market/out/TossPaymentsService.java"]),
    ("op38-shortfall", [P + "L38Shortfall.java"]),
    ("op39-to-dto", [P + "l39/"]),
    ("op40-model-type", [P + "L40Coupon.java"]),
    ("op41-payees", [P + "L41Payees.java"]),
    ("op42-open-payout", [P + "L42PayoutBook.java"]),
    ("op43-seller-sales", [P + "L43SellerSales.java"]),
    ("op44-split-fee", [P + "L44Split.java"]),
    ("op45-ready-filter", [P + "L45ReadyFilter.java"]),
    ("op46-job-runs", [P + "L46JobRuns.java"]),
    ("op47-write-count", [P + "L47WriteCount.java"]),
    ("op48-wallet-receipt", [P + "L48PayoutReceipt.java"]),
    ("op49-step-order", [P + "L49Pipeline.java"]),
    ("op50-slot-key", [P + "L50SlotKey.java"]),
]

COURSES = {
    "order-payout": {
        "example": "order-payout",
        "bundle": HERE / "order-payout",
        "steps": ORDER_PAYOUT_STEPS,
        "dev_port": 18081,
    },
}


# ───────────────────────── 공통 도구 ─────────────────────────

def _course(key: str) -> dict:
    if key not in COURSES:
        raise RuntimeError(f"이 채점기는 '{key}' 수업을 모르고 있어요. 지원하는 수업: {', '.join(COURSES)}")
    return COURSES[key]


def _token(token: str) -> str:
    if not isinstance(token, str) or not TOKEN_RE.match(token):
        raise RuntimeError("수업 토큰 형식이 올바르지 않아요. MQ에서 수업을 다시 열어 주세요.")
    return token


def _step_index(course: dict, step: str) -> int:
    for i, (sid, _) in enumerate(course["steps"]):
        if sid == step:
            return i
    raise RuntimeError(f"'{step}'은(는) 이 수업에 없는 스텝이에요.")


def _test_class(index: int) -> str:
    return f"S{index + 1:02d}Test"


def _copy_tree(src: Path, dst: Path, *, skip_dirs=SKIP_DIRS, skip_prefixes=(), overwrite=True) -> None:
    for root, dirs, files in os.walk(src):
        rel_root = Path(root).relative_to(src)
        dirs[:] = [d for d in dirs if d not in skip_dirs and not (Path(root) / d).is_symlink()]
        for name in files:
            rel = (rel_root / name).as_posix()
            if any(rel.startswith(p) for p in skip_prefixes):
                continue
            s = Path(root) / name
            if s.is_symlink():
                continue
            d = dst / rel
            if d.exists() and not overwrite:
                continue
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(s, d)


def _example_dir(course: dict) -> Path:
    path = EXAMPLES / course["example"]
    if not (path / "gradlew").exists():
        raise RuntimeError(f"신뢰 예제 원본을 찾지 못했어요: {path}")
    return path


def _work_path(work) -> Path:
    work = Path(work)
    if not work.is_absolute():
        raise RuntimeError("작업 폴더는 절대 경로여야 해요.")
    return work


# ───────────────────────── prepare ─────────────────────────

def prepare(key: str, work, token: str) -> None:
    """작업 폴더에 실습 프로젝트를 복사해요. 학습자가 할 일은 대신 하지 않아요."""
    course = _course(key)
    _token(token)
    work = _work_path(work)
    work.mkdir(parents=True, exist_ok=True)
    example = _example_dir(course)
    bundle = course["bundle"]

    # 이미 준비한 폴더면 학습자 수정분을 덮어쓰지 않아요.
    first_time = not (work / "MQ-실습안내.txt").exists()

    # 1) 예제 원본(빌드 산출물·예제 테스트 제외)  2) 수업용 준비 코드(빈칸)  3) 채점 테스트 사본(직접 돌려 보기용)
    _copy_tree(example, work, skip_prefixes=SKIP_PREFIXES, overwrite=False)
    _copy_tree(bundle / "starter", work, overwrite=first_time)
    _copy_tree(bundle / "tests", work, overwrite=True)
    try:
        os.chmod(work / "gradlew", 0o755)
    except OSError:
        pass
    (work / "MQ-실습안내.txt").write_text(
        "이 폴더가 order-payout 실습 프로젝트예요.\n"
        "src/main/java/com/back/practice 와 스텝 안내에 나온 파일만 고치세요.\n"
        "src/test/java/com/back/mq 는 직접 돌려 보는 사본이에요. 채점은 MQ가 가진 원본 테스트로 해요.\n"
        "직접 실행: .\\gradlew.bat test --tests com.back.mq.S01Test  (macOS/Linux: sh gradlew ...)\n",
        encoding="utf-8",
    )


# ───────────────────────── 채점 실행 ─────────────────────────

def _assemble(course: dict, run: Path, learner: Path | None, upto: int, tests: list[str]) -> list[str]:
    """신뢰 원본으로 실행 폴더를 만들고 허용한 학습자 파일만 덮어써요. 덮어쓴 파일 목록을 돌려줘요."""
    example = _example_dir(course)
    bundle = course["bundle"]
    if run.exists():
        for name in ("src", "gradle"):
            shutil.rmtree(run / name, ignore_errors=True)
        shutil.rmtree(run / "build" / "test-results", ignore_errors=True)
    run.mkdir(parents=True, exist_ok=True)

    _copy_tree(example, run, skip_prefixes=SKIP_PREFIXES)
    _copy_tree(bundle / "starter", run)

    used: list[str] = []
    if learner is not None:
        allowed: list[str] = []
        for _, paths in course["steps"][: upto + 1]:
            allowed.extend(paths)
        for rel in dict.fromkeys(allowed):
            if rel.endswith("/"):
                src_dir = learner / rel
                dst_dir = run / rel
                shutil.rmtree(dst_dir, ignore_errors=True)
                if src_dir.is_dir() and not src_dir.is_symlink():
                    for f in src_dir.rglob("*.java"):
                        if not f.resolve().is_relative_to(learner.resolve()) or f.is_symlink() or not f.is_file() or f.stat().st_size > MAX_LEARNER_FILE:
                            continue
                        r = f.relative_to(learner).as_posix()
                        (run / r).parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(f, run / r)
                        used.append(r)
            else:
                f = learner / rel
                if f.resolve().is_relative_to(learner.resolve()) and f.is_file() and not f.is_symlink() and f.stat().st_size <= MAX_LEARNER_FILE:
                    (run / rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(f, run / rel)
                    used.append(rel)
                elif not f.exists() and not rel.endswith("application.yml"):
                    # 지운 파일은 준비 코드 그대로 둬요(지운다고 통과하지 않게).
                    pass

    test_src = bundle / "tests" / "src" / "test" / "java" / "com" / "back" / "mq"
    test_dst = run / "src" / "test" / "java" / "com" / "back" / "mq"
    test_dst.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(test_src / "MqSpringTest.java", test_dst / "MqSpringTest.java")
    for t in tests:
        shutil.copyfile(test_src / f"{t}.java", test_dst / f"{t}.java")
    return used


def _gradle_cmd(run: Path) -> list[str]:
    if os.name == "nt":
        return [str(run / "gradlew.bat")]
    return ["sh", str(run / "gradlew")]


def _run_gradle(run: Path, tests: list[str], timeout: int = GRADLE_TIMEOUT) -> tuple[int, str, float]:
    cmd = _gradle_cmd(run) + ["test", "--rerun", "--console=plain", "--no-configuration-cache", "--no-watch-fs"]
    for t in tests:
        cmd += ["--tests", f"com.back.mq.{t}"]
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith(("SPRING_", "SERVER_", "CUSTOM_", "JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS"))}
    env.setdefault("GRADLE_OPTS", "-Dfile.encoding=UTF-8")
    started = time.monotonic()
    # 파이프 대신 파일로 받아요. Gradle 데몬이 파이프를 물고 있어도 기다리지 않게요.
    log_path = run / "mq-gradle.log"
    try:
        with open(log_path, "wb") as log:
            proc = subprocess.run(
                cmd, cwd=str(run), shell=False, stdout=log, stderr=subprocess.STDOUT, timeout=timeout, env=env,
                stdin=subprocess.DEVNULL,
            )
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"Gradle 실행이 {timeout}초 안에 끝나지 않았어요. 무한 반복이나 멈춘 코드가 없는지 확인하세요.")
    except FileNotFoundError:
        raise RuntimeError("Gradle 래퍼를 실행하지 못했어요. JDK 25가 설치돼 있는지 확인하세요.")
    out = log_path.read_bytes().decode("utf-8", "replace") if log_path.exists() else ""
    return proc.returncode, out, time.monotonic() - started


def _parse_results(run: Path) -> dict[str, dict]:
    results: dict[str, dict] = {}
    folder = run / "build" / "test-results" / "test"
    if not folder.is_dir():
        return results
    for xml in folder.glob("TEST-com.back.mq.*.xml"):
        try:
            root = ET.parse(xml).getroot()
        except ET.ParseError:
            continue
        name = root.get("name", "").rsplit(".", 1)[-1]
        tests = int(root.get("tests", "0"))
        failed = int(root.get("failures", "0")) + int(root.get("errors", "0")) + int(root.get("skipped", "0"))
        messages = []
        for case in root.iter("testcase"):
            for tag in ("failure", "error"):
                for node in case.iter(tag):
                    msg = (node.get("message") or node.text or "").strip()
                    messages.append(f"{case.get('name')}: {msg}")
        results[name] = {"tests": tests, "failed": failed, "messages": messages}
    return results


def _compile_errors(output: str) -> str:
    lines = [l for l in output.splitlines() if re.search(r"\.java:\d+: (error|오류)", l) or "error:" in l]
    if not lines:
        lines = [l for l in output.splitlines() if "FAILURE" in l or "What went wrong" in l or "Exception" in l][:5]
    text = "\n".join(lines[:8])
    # 임시 폴더 경로는 학습자에게 의미가 없어 지워요.
    return re.sub(r"[A-Za-z]:\\[^\s]*?\\src\\|/[^\s]*?/src/", "src/", text)


def run_steps(key: str, step_ids: list[str], learner, run_dir: Path | None = None, upto: str | None = None) -> dict:
    """prove.py와 check가 함께 쓰는 실행기. 스텝 여러 개의 채점 테스트를 Gradle 한 번으로 돌려요."""
    course = _course(key)
    indexes = [_step_index(course, s) for s in step_ids]
    last = _step_index(course, upto) if upto else max(indexes)
    tests = [_test_class(i) for i in indexes]
    run = run_dir or Path(tempfile.mkdtemp(prefix="mq-op-"))
    used = _assemble(course, run, Path(learner) if learner else None, last, tests)
    code, output, seconds = _run_gradle(run, tests)
    results = _parse_results(run)
    return {"code": code, "output": output, "seconds": seconds, "results": results, "used": used, "tests": tests}


def _port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


# ───────────────────────── check ─────────────────────────

def check(key: str, step: str, work, token: str) -> str:
    course = _course(key)
    _token(token)
    work = _work_path(work)
    index = _step_index(course, step)
    if not (work / "settings.gradle.kts").is_file() or not (work / "src" / "main" / "java" / "com" / "back" / "practice").is_dir():
        raise RuntimeError("작업 폴더에 실습 프로젝트가 없어요. 수업 준비(prepare)가 끝났는지 확인하세요.")

    test = _test_class(index)
    # Windows에서는 Gradle 데몬이 잠깐 파일을 잡고 있을 수 있어 정리 오류는 무시해요.
    with tempfile.TemporaryDirectory(prefix="mq-verified-", ignore_cleanup_errors=True) as directory:
        report = run_steps(key, [step], work, run_dir=Path(directory))
    result = report["results"].get(test)

    if result is None:
        detail = _compile_errors(report["output"])
        raise RuntimeError(
            "컴파일이나 앱 준비 단계에서 멈춰 테스트까지 가지 못했어요.\n"
            + (detail or "Gradle 출력에서 원인을 찾지 못했어요. 직접 .\\gradlew.bat compileJava를 실행해 보세요.")
        )
    if result["tests"] == 0 or result["failed"]:
        first = result["messages"][0] if result["messages"] else "실패 이유를 읽지 못했어요."
        raise RuntimeError(
            f"{test}의 검사 {result['tests']}개 중 {result['failed']}개가 실패했어요.\n"
            + first[:700]
        )

    if report["code"] != 0:
        raise RuntimeError("테스트 결과가 있어도 빌드가 정상 종료하지 않았어요. 빌드 로그를 확인하세요.")

    # 50강 필수 정리: 직접 켠 개발 서버(18081)를 꺼야 끝나요.
    if index == len(course["steps"]) - 1 and _port_open(course["dev_port"]):
        raise RuntimeError(
            f"테스트는 통과했지만 127.0.0.1:{course['dev_port']}에서 서버가 아직 실행 중이에요. "
            "bootRun을 실행한 터미널에서 Ctrl+C를 눌러 끄고 다시 확인하세요."
        )

    files = ", ".join(Path(u).name for u in report["used"][-3:]) or "준비 코드"
    return (
        f"{test} 통과: 검사 {result['tests']}개가 모두 맞았어요. "
        f"신뢰 원본에 내 파일({files} 등 {len(report['used'])}개)을 넣어 실제로 컴파일하고 "
        f"JUnit으로 동작을 확인했어요. 걸린 시간 {report['seconds']:.0f}초."
    )


if __name__ == "__main__":  # 수동 확인용: python check.py <work> <token> <step>
    if len(sys.argv) == 4:
        print(check("order-payout", sys.argv[3], Path(sys.argv[1]).resolve(), sys.argv[2]))
