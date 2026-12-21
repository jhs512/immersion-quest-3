"""Check every source unit against its task keys and the runnable Spring example."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = ROOT / "examples/order-payout"
LESSON = ROOT / "courses/redesigned/order-payout.json"
SOURCES = """
MemberDataInit PostDataInit Post BoundaryPracticeTest PostMember MemberEventListener
PostEventListener MemberFacade PostFacade MemberPolicy RsData MemberJoinUseCase
BoundaryPracticeTest MemberApiClient PostMember ReplicaMember BaseMember PostEventListener
PostSyncMemberUseCase PostSyncMemberUseCase Post PostDataInit
CashSyncMemberUseCase CashCreateWalletUseCase CashDataInit CashFacade CashEventListener
PostFacade MemberGetRandomSecureTipUseCase MarketSyncMemberUseCase PostApiClient MarketCreateProductUseCase
MarketCreateCartUseCase MarketCreateOrderUseCase CashCompleteOrderPaymentUseCase ApiV1OrderController
application CashEventListener Post HasModelTypeCode
PayoutSyncMemberUseCase PayoutCreatePayoutUseCase MarketApiClient PayoutAddPayoutCandidateItemsUseCase
PayoutCollectPayoutItemsMoreUseCase BatchConfig PayoutCollectItemsAndCompletePayoutsBatchJobConfig
PayoutCompletePayoutsMoreUseCase PayoutCollectItemsAndCompletePayoutsBatchJobConfig PayoutScheduler
""".split()


def render():
    lesson = json.loads(LESSON.read_text(encoding="utf8"))
    ids = json.loads((HERE / "ids.json").read_text(encoding="utf8"))
    tasks = lesson["tasks"]
    titles = {task["id"]: task["title"] for task in tasks}
    numbers = {task["id"]: i for i, task in enumerate(tasks, 1)}
    keys = {value: name.split("/")[2] for name, value in ids.items()
            if name.startswith("stp/order-payout/")}
    units = [u for chapter in lesson["chapters"] for u in chapter["units"]]
    assert len(units) == 52 and len(SOURCES) == 50
    assert [s["id"] for u in units for s in u["steps"]] == list(numbers)
    rows = [
        "# 원문 50강과 MQ 문제 연결표", "",
        "[원문](https://www.slog.gg/p/14873)의 강 번호를 기준으로 읽어요. "
        "MQ 문제 1~5는 기록 읽기와 실행 준비예요. "
        "예제 링크는 직접 열어 볼 파일이에요. 중간 구조는 BoundaryPracticeTest에서도 비교할 수 있어요.", "",
        "|원문|단원|MQ 문제와 확인할 내용|예제에서 볼 곳|", "|---|---|---|---|",
    ]
    for n, (unit, source) in enumerate(zip(units[2:], SOURCES), 1):
        prefix = f"{n:02}"
        assert unit["title"].startswith(prefix + " · ")
        steps = unit["steps"]
        assert len(steps) >= 2
        assert all(keys[s["id"]].startswith(prefix) for s in steps)
        labels = "<br>".join(f'{numbers[s["id"]]}. {titles[s["id"]]}' for s in steps)
        ext = "yml" if source == "application" else "java"
        path, = (APP / "src").rglob(f"{source}.{ext}")
        rows.append(f'|{n}강|{unit["title"].split(" · ", 1)[1]}|{labels}|'
                    f'[{source}]({path.relative_to(APP).as_posix()})|')
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    target = APP / "lessons.md"
    content = render()
    if "--check" in sys.argv:
        if target.read_text(encoding="utf8") != content:
            raise SystemExit("Stale lesson map")
    else:
        target.write_text(content, encoding="utf8")
    print("50 source units matched to MQ tasks and local files")
