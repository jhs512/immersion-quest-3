"""order-payout 50단계 실동작 증명 스크립트.

사용법 (저장소 어디서든):
    python live/commerce/prove.py            # 빠른 증명: Gradle 네 번(준비 코드 전부 실패 / 정답 전부 통과 / 흔한 오답 거절 / check API)
    python live/commerce/prove.py --each     # 느린 증명: 50단계마다 check()를 준비 상태·정답 상태로 각각 호출(Gradle 100번)
    python live/commerce/prove.py --keep     # 임시 작업 폴더를 지우지 않고 경로를 출력

판정
1. prepare 전에는 check가 RuntimeError를 내요.
2. 준비 코드(starter) 그대로면 50개 채점 테스트가 모두 실패해요(컴파일은 성공해야 해요).
3. 정답(solution)을 넣으면 50개 모두 통과해요.
4. 흔한 오답을 넣으면 해당 테스트가 실패해요.
5. check() API가 실패 시 RuntimeError, 성공 시 한글 증거 문자열을 돌려줘요.
"""
from __future__ import annotations

import argparse
import importlib.util
import secrets
import shutil
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEY = "order-payout"
BUNDLE = HERE / KEY
P = "src/main/java/com/back/practice/"
J = "src/main/java/com/back/"


def load_check():
    spec = importlib.util.spec_from_file_location("mq_commerce_check", HERE / "check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# 흔한 오답: (스텝 id, 파일, 정답에서 바꿀 문자열, 바꿀 내용)
WRONG = [
    ("op01-join-all", P + "L01JoinAll.java", "    @Transactional\n    public void joinAll", "    public void joinAll"),
    ("op06-post-event", P + "L06ScoreBoard.java", "    @EventListener\n", "\n"),
    ("op09-post-facade", J + "boundedContext/post/app/PostFacade.java",
     "    @Transactional\n    public RsData<Post> writeByUsername", "    public RsData<Post> writeByUsername"),
    ("op10-policy-number", J + "boundedContext/member/app/MemberGetRandomSecureTipUseCase.java",
     "memberPolicy.getNeedToChangePasswordDays()", "90"),
    ("op18-join-listener", P + "L18JoinCounter.java",
     "@TransactionalEventListener(phase = AFTER_COMMIT)", "@org.springframework.context.event.EventListener"),
    ("op27-created-once", P + "L27PointSync.java", "        if (isNew) {\n", "        if (true) {\n"),
    ("op28-post-batch", P + "L28PostBatch.java", "    @Transactional\n    public int writeAll", "    public int writeAll"),
    ("op36-order-number", J + "boundedContext/market/in/ApiV1OrderController.java",
     'startsWith("order-" + order.getId() + "-")', 'startsWith("order-")'),
    ("op44-split-fee", P + "L44Split.java",
     "long fee = MarketPolicy.calculatePayoutFee(salePrice, payoutRate);", "long fee = salePrice / 10;"),
    ("op45-ready-filter", P + "L45ReadyFilter.java", "date.isBefore(cutoff)", "!date.isAfter(cutoff)"),
    ("op47-write-count", P + "L47WriteCount.java", " where job_execution_id = ?", " where job_execution_id <> ?"),
    ("op50-slot-key", P + "L50SlotKey.java", "ChronoUnit.HOURS", "ChronoUnit.MINUTES"),
]


def make_work(check, root: Path, name: str, solution: bool) -> Path:
    work = root / name
    work.mkdir(parents=True)
    check.prepare(KEY, work, secrets.token_hex(5))
    if solution:
        # 05강 정답은 파일을 옮기는 것이라 옛 위치를 지워요.
        shutil.rmtree(work / P / "l05" / "misc", ignore_errors=True)
        check._copy_tree(BUNDLE / "solution", work)
    return work


def summarize(report: dict, expect_pass: bool, label: str, wanted: list[str]) -> bool:
    ok = True
    for test in wanted:
        r = report["results"].get(test)
        if r is None:
            print(f"  [X] {label} {test}: 결과 없음(컴파일 실패?)")
            ok = False
            continue
        passed = r["tests"] > 0 and r["failed"] == 0
        if passed != expect_pass:
            ok = False
            why = r["messages"][0][:300] if r["messages"] else ""
            print(f"  [X] {label} {test}: 기대={'통과' if expect_pass else '실패'} 실제={'통과' if passed else '실패'} {why}")
    if not ok and not report["results"]:
        print(report["output"][-4000:])
    print(f"  {'[OK]' if ok else '[FAIL]'} {label}: {len(wanted)}개 ({report['seconds']:.0f}초)")
    return ok


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--each", action="store_true", help="50단계마다 check()를 따로 호출해요(느림)")
    parser.add_argument("--keep", action="store_true", help="임시 폴더를 남겨요")
    args = parser.parse_args()

    check = load_check()
    steps = [sid for sid, _ in check.ORDER_PAYOUT_STEPS]
    tests = [check._test_class(i) for i in range(len(steps))]
    assert len(steps) == 50, "스텝은 50개여야 해요"
    root = Path(tempfile.mkdtemp(prefix="mq-op-prove-"))
    all_ok = True
    started = time.monotonic()
    try:
        # 1. prepare 전
        empty = root / "empty"
        empty.mkdir()
        try:
            check.check(KEY, steps[0], empty, "0123456789")
            print("  [X] prepare 전인데 check가 통과했어요")
            all_ok = False
        except RuntimeError as e:
            print(f"  [OK] prepare 전 check 거절: {str(e)[:60]}")

        starter = make_work(check, root, "starter", solution=False)
        solution = make_work(check, root, "solution", solution=True)
        assert (starter / P / "L01JoinAll.java").is_file()
        assert (starter / "src/test/java/com/back/mq/S01Test.java").is_file()
        assert not (starter / "build").exists(), "빌드 산출물은 복사하지 않아요"

        # 2. 준비 코드: 전부 실패
        print("[2] 준비 코드 그대로 50개 실행 …")
        rep = check.run_steps(KEY, steps, starter, run_dir=root / "run-starter", upto=steps[-1])
        all_ok &= summarize(rep, False, "준비 코드", tests)

        # 3. 정답: 전부 통과
        print("[3] 정답 50개 실행 …")
        rep = check.run_steps(KEY, steps, solution, run_dir=root / "run-solution", upto=steps[-1])
        all_ok &= summarize(rep, True, "정답", tests)

        # 4. 흔한 오답: 해당 테스트 실패
        print("[4] 흔한 오답 …")
        wrong = root / "wrong"
        shutil.copytree(solution, wrong)
        for sid, rel, old, new in WRONG:
            f = wrong / rel
            text = f.read_text(encoding="utf-8")
            if old not in text:
                print(f"  [X] 오답 만들기 실패 {sid}: '{old[:40]}' 없음")
                all_ok = False
                continue
            f.write_text(text.replace(old, new, 1), encoding="utf-8")
        wrong_ids = [w[0] for w in WRONG]
        rep = check.run_steps(KEY, wrong_ids, wrong, run_dir=root / "run-wrong", upto=steps[-1])
        all_ok &= summarize(rep, False, "흔한 오답", [check._test_class(steps.index(s)) for s in wrong_ids])

        # 5. check API
        print("[5] check() API …")
        sample = [steps[0], steps[49]] if not args.each else steps
        for i, sid in enumerate(sample):
            token_s, token_ok = secrets.token_hex(5), secrets.token_hex(5)
            try:
                check.check(KEY, sid, starter, token_s)
                print(f"  [X] {sid}: 준비 코드인데 통과")
                all_ok = False
            except RuntimeError as e:
                print(f"  [OK] {sid} 준비 코드 거절: {str(e).splitlines()[0][:80]}")
            try:
                evidence = check.check(KEY, sid, solution, token_ok)
                print(f"  [OK] {sid} 정답 통과: {evidence[:90]}")
            except RuntimeError as e:
                print(f"  [X] {sid} 정답인데 실패: {e}")
                all_ok = False
    finally:
        if args.keep:
            print(f"임시 폴더: {root}")
        else:
            shutil.rmtree(root, ignore_errors=True)

    print(f"\n{'모두 통과' if all_ok else '실패 있음'} · {time.monotonic() - started:.0f}초")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
