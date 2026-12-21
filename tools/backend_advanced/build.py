"""Build the offline course and isolated player fixtures. Run with --check in CI."""
import hashlib
import json
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
KEY = "backend-advanced"


IDS_PATH = HERE / "ids.json"
IDS = json.loads(IDS_PATH.read_text(encoding="utf8")) if IDS_PATH.exists() else {}


def code(kind, key):
    identity = f"{kind}/{key}"
    if identity not in IDS:
        if "--check" in sys.argv:
            raise ValueError(identity)
        IDS[identity] = kind + "_" + str(uuid.uuid4())
    return IDS[identity]


def emit(path, value):
    raw = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()
    if "--check" in sys.argv:
        if not path.exists() or path.read_bytes() != raw:
            raise SystemExit(f"Stale: {path}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def build_lesson(key):
    lines = (HERE / f"{key}.txt").read_text(encoding="utf8").splitlines()
    title, description, *sources = lines[0].split("|")
    chapters, tasks = [], []
    for line in lines[1:]:
        if not line:
            continue
        if line.startswith("#"):
            label, objective = line[1:].split("|")
            chapter = dict(id=code("chp", key + label), title=label, objectives=[objective], units=[])
            chapters.append(chapter)
        elif line.startswith(">"):
            label, objective, premise = line[1:].split("|")
            unit = dict(id=code("unt", key + label), title=label, objectives=[objective],
                        premise=premise, steps=[])
            chapter["units"].append(unit)
        else:
            # Stable short key, learning goal, prompt, question, answer, distractor, hint, explanation.
            name, goal, body, question, answer, wrong, hint, why = line.split("|")
            step = code("stp", key + "/" + name)
            unit["steps"].append(dict(id=step, objectives=[goal]))
            if wrong:
                choices = [answer, wrong]
                if int(step[-1], 16) % 2:
                    choices.reverse()
                solution = "ab"[choices.index(answer)]
                interaction = dict(kind="choice", answer=solution,
                                   options=[dict(id=i, text=v) for i, v in zip("ab", choices)])
            else:
                solution, *aliases = answer.split("/")
                interaction = dict(kind="fill", accepted=[solution, *aliases])
            tasks.append(dict(id=step, title=goal.rstrip("."), goal=body.replace("~", "\n\n"),
                              question=question, language="java", code_flow=False, required=True,
                              starter_code="", solution=solution, interaction=interaction, retry_hint=hint,
                              narration=[dict(action="say", target="text:" + goal.rstrip(".") + "#1", text=goal),
                                         dict(action="say", target="problem", text=hint),
                                         dict(action="say", target="problem", text=why)]))
    tasks[0]["narration"][:0] = [dict(action="say", text=description),
                                 dict(action="say", text="먼저 결과를 예상하고 제출해요. 틀리면 안내를 보고 조건을 다시 비교해요.")]
    assert len({t["id"] for t in tasks}) == len(tasks)
    return dict(schema_version=2, id=code("lsn", key), revision=key + "-1", title=title,
                description=description, objectives=[c["objectives"][0] for c in chapters],
                sources=sources, review_enabled=False, sections=[], chapters=chapters, tasks=tasks)


def main():
    categories = dict(events="주문 전달", search="상품 검색", deploy="앱 배포", commerce="주문과 정산")
    course = dict(schema_version=2, id=code("crs", KEY), title="백엔드 심화",
                  description="주문 한 건을 보내고 상품을 찾아봐요. 앱을 복구하고 판매 대금이 정산되기까지 따라가요.",
                  objectives=["주문이 전달되는 경로를 따라가요.", "동의어와 초성으로 상품을 찾아요.", "앱을 배포하고 복구를 확인해요.", "주문과 정산의 각 단계를 검증해요."],
                  scope_note="설치 없이 예상과 기록을 비교하며 풀 수 있어요. 직접 실행은 소스 폴더 examples/backend-advanced와 examples/order-payout의 안내를 따라가세요. MQ는 제출한 답을 채점해요.",
                  repository="jhs512/mq3-course-redesigned-" + KEY,
                  categories=[dict(id=k, title=v) for k, v in categories.items()], lessons=[])
    catalog = dict(key=KEY, lessons=[])
    for key, pilot, group in [
        ("kafka-basics", "캎", "events"), ("spring-kafka", "켚", "events"),
        ("elasticsearch-basics", "색", "search"), ("spring-elasticsearch", "찾", "search"),
        ("kubernetes-lab", "팟", "deploy"),
        ("order-payout", "셈", "commerce"),
    ]:
        lesson = build_lesson(key)
        digest = emit(ROOT / "courses/redesigned" / f"{key}.json", lesson)
        ref = dict(id=lesson["id"], title=lesson["title"], revision=lesson["revision"],
                   sha256=digest, review_enabled=False)
        course["lessons"].append(dict(**ref, repository="jhs512/mq3-lesson-redesigned-" + key,
                                      category=group, track="advanced", required=True, prerequisites=[]))
        catalog["lessons"].append(dict(key=key, revision=lesson["revision"],
                                       validation=dict(pilot=pilot, driver="code", label=lesson["title"])))
        if key == "order-payout":
            catalog["lessons"][-1]["validation"]["retryWalkthrough"] = True
        emit(ROOT / "tests/fixtures/player-pilot" / pilot / "course.json",
             dict(schema_version=2, id=code("crs", pilot), title="플레이어 검증 코스",
                  description="개발 검증에만 사용해요.", repository="mq3-validation/course",
                  lessons=[dict(**ref, repository="mq3-validation/lesson")]))
        reject = []
        for number, task in enumerate(lesson["tasks"], 1):
            correct = task["solution"]
            wrong = "오답"
            if task["interaction"]["kind"] == "choice":
                wrong = "a" if correct == "b" else "b"
            reject.append(dict(step=number, replacements=[[correct, wrong]], reason=task["retry_hint"]))
        emit(ROOT / "tests/lesson-cases" / f"{key}.json",
             dict(course=f"tests/fixtures/player-pilot/{pilot}/course.json",
                  lesson=f"courses/redesigned/{key}.json",
                  expected_outputs=[[] for _ in lesson["tasks"]], reject=reject))
        print(key, len(lesson["tasks"]))
    emit(IDS_PATH, IDS)
    emit(HERE / "catalog.json", catalog)
    emit(ROOT / "courses/redesigned-courses/backend-advanced.json", course)


if __name__ == "__main__":
    main()
