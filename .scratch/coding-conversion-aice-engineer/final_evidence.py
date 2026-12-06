"""Issue #12 closing evidence: for each public course, read course.json@main and every pinned lesson tag.

Checks per course: main commit, course.json sha256/bytes, pinned lesson count, each lesson.json at its pinned
tag matches the pinned sha256, total steps, steps that still carry an `interaction`.
Also re-checks the engineer-practical history correction (one-line difference against its parent commit).

    python .scratch/coding-conversion-aice-engineer/final_evidence.py
"""
import base64
import hashlib
import importlib.util
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('trace_publisher', ROOT / 'tools/publish-coding-trace-reset.py')
trace = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trace)


def gh(path, tries=5):
    for attempt in range(tries):
        try:
            return trace.gh(path)
        except RuntimeError:
            if attempt == tries - 1:
                raise
            time.sleep(3)


def blob(repository, path, ref):
    return base64.b64decode(gh(f'repos/{repository}/contents/{path}?ref={ref}')['content'])


def lesson_check(row):
    raw = blob(row['repository'], 'lesson.json', row['revision'])
    lesson = json.loads(raw)
    tasks = lesson.get('tasks', [])
    left = [t['id'] for t in tasks if t.get('interaction')]
    return row['repository'], hashlib.sha256(raw).hexdigest() == row['sha256'], len(tasks), left


ok = True
for name in ['java-backend', 'aice-associate', 'engineer-practical']:
    repository = 'jhs512/mq3-course-redesigned-' + name
    commit = gh(f'repos/{repository}/commits/main')['sha']
    raw = blob(repository, 'course.json', commit)
    course = json.loads(raw)
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lesson_check, course['lessons']))
    bad_pin = [r for r, match, _, _ in results if not match]
    left = {r: ids for r, _, _, ids in results if ids}
    steps = sum(n for _, _, n, _ in results)
    ok &= not bad_pin and not left
    print(f'{name}: main {commit} course.json sha256 {hashlib.sha256(raw).hexdigest()} bytes {len(raw)}')
    print(f'  pinned lessons {len(course["lessons"])} (all tag bytes match pin: {not bad_pin}) steps {steps} '
          f'interaction {sum(len(v) for v in left.values())}')
    if bad_pin:
        print('  pin mismatch', bad_pin)
    if left:
        print('  interaction left', left)

# The history correction: parent vs main must differ in exactly the one summary line.
repository = 'jhs512/mq3-course-redesigned-engineer-practical'
before = blob(repository, 'course.json', 'ffe236f108f4cddee47e11bd112a697fae78eb59').decode().splitlines()
after = blob(repository, 'course.json', 'main').decode().splitlines()
changed = [(a, b) for a, b in zip(before, after) if a != b]
correction = len(before) == len(after) and len(changed) == 1 and '75개' in changed[0][0] and changed[0][1] == changed[0][0].replace('75개', '80개')
ok &= correction
print('history correction one line 75→80 only:', correction)
print('RESULT', 'OK' if ok else 'FAIL')
