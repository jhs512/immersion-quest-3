"""Count interaction (choice/fill/fill_fields/order) steps in the PUBLISHED courses.

Reads course.json from each public course repo's main, fetches every pinned
lesson.json at its immutable revision tag with `gh api`, checks the sha256 pin,
and prints per-course and per-lesson counts. Usage: python count_published.py OUT_DIR
"""
import collections, hashlib, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

COURSES = ["java-backend", "aice-associate", "engineer-practical"]
out = sys.argv[1] if len(sys.argv) > 1 else "published"
os.makedirs(out, exist_ok=True)

def raw(repo, path, ref=None):
    url = f"repos/{repo}/contents/{path}" + (f"?ref={ref}" if ref else "")
    return subprocess.run(["gh", "api", url, "-H", "Accept: application/vnd.github.raw"],
                          capture_output=True, check=True).stdout

jobs = []
for c in COURSES:
    course = json.loads(raw(f"jhs512/mq3-course-redesigned-{c}", "course.json"))
    jobs += [(c, l) for l in course["lessons"]]

def fetch(job):
    c, l = job
    p = os.path.join(out, f"{l['repository'].split('/')[1]}@{l['revision']}.json")
    if not os.path.exists(p):
        open(p, "wb").write(raw(l["repository"], "lesson.json", l["revision"]))
    b = open(p, "rb").read()
    return c, l, hashlib.sha256(b).hexdigest() == l["sha256"], json.loads(b)

with ThreadPoolExecutor(12) as ex:
    results = list(ex.map(fetch, jobs))

bad = [l["repository"] for _, l, ok, _ in results if not ok]
print("lessons", len(results), "sha256 mismatch", bad)
total, inter = collections.Counter(), collections.Counter()
for c, l, _, lesson in results:
    hits = [t for t in lesson["tasks"] if "interaction" in t]
    total[c] += len(lesson["tasks"]); inter[c] += len(hits)
    if hits:
        kinds = collections.Counter(t["interaction"]["kind"] for t in hits)
        print(f"  {c} {l['revision']}: {len(hits)}/{len(lesson['tasks'])} {dict(kinds)}")
for c in COURSES:
    print(f"{c}: {inter[c]} interaction / {total[c]} steps")
