"""Publish node-backpressure-2: the 「drain까지 기다리기」 step without 코드 흐름 보기.

The step's starter queues 100 chunks in a Writable, so tracing it reads hundreds of stream objects per
step and passes the 20 s trace limit (38 s); the app showed an error instead of a flow. The new revision
only adds `code_flow: false` to that step (stp_53bb5646); problems, grading and narration are unchanged.

Plan by default: checks the local build, reads the live Java course and prints the scoped change without
writing anything. Publishing commits lesson.json to the lesson repository's main and creates the new
immutable tag node-backpressure-2 (node-backpressure-1 is kept), then changes only that lesson's revision
and sha256 in the live course with a contents SHA (gated_put) and adds one change-history entry. Other
lessons, previews and metadata stay byte-identical; anything else moving stops the run.

  python tools/publish-node-backpressure-code-flow.py              # plan (read-only)
  python tools/publish-node-backpressure-code-flow.py --publish
"""
import argparse
import base64
import copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'tools' / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Every contents write passes the publish gate first (tools/library_sets/support.py gated_put).
publish_gate = load('library_set_support', 'library_sets/support.py')
coding = load('node_backpressure_coding_publisher', 'publish-coding-conversions.py')
gh = coding.gh

COURSE = 'jhs512/mq3-course-redesigned-java-backend'
REPOSITORY = 'jhs512/mq3-lesson-redesigned-node-backpressure'
OLD = dict(revision='node-backpressure-1', sha256='fdbcd635d12ef6e66c80c05dbb60a8e5c62130503c5cee405b491ddcd4ce5c25')
STEP = 'stp_53bb5646-4231-4b4d-9f06-2328db1c3568'
SUMMARY = '역압 수업의 「drain까지 기다리기」 스텝에서 코드 흐름 보기를 껐어요.'


def prepared():
    course = json.loads((ROOT / 'courses/redesigned-courses/java-backend.json').read_text(encoding='utf-8'))
    ref = next(r for r in course['lessons'] if r['repository'] == REPOSITORY)
    raw = (ROOT / 'courses/redesigned/node-backpressure.json').read_bytes()
    lesson = json.loads(raw)
    if hashlib.sha256(raw).hexdigest() != ref['sha256'] or lesson['id'] != ref['id'] or lesson['revision'] != ref['revision']:
        raise ValueError('Prepared lesson identity/hash differs from the bundle')
    if ref['revision'] == OLD['revision']:
        raise ValueError('The bundle still pins the old revision')
    off = [t['id'] for t in lesson['tasks'] if t.get('code_flow') is False]
    if off != [STEP]:
        raise ValueError(f'Expected code flow off only for {STEP}, found {off}')
    return course, ref, raw


def merge_course(remote, ref):
    if remote.get('repository') != COURSE:
        raise ValueError('Unexpected course identity')
    value = copy.deepcopy(remote)
    at = next(i for i, r in enumerate(value['lessons']) if r['repository'] == REPOSITORY)
    live = value['lessons'][at]
    if live['id'] != ref['id']:
        raise ValueError('Live lesson id differs')
    if (live['revision'], live['sha256']) not in ((OLD['revision'], OLD['sha256']), (ref['revision'], ref['sha256'])):
        raise ValueError(f'Live pin is neither the old nor the new revision: {live["revision"]}')
    value['lessons'][at] = dict(live, revision=ref['revision'], sha256=ref['sha256'])
    history = value.setdefault('change_history', [])
    if not any(h.get('summary') == SUMMARY for h in history):
        entry = next(h for h in json.loads((ROOT / 'tools/redesigned_courses/release.json').read_text(encoding='utf-8'))['course_changes']['java']
                     if h['summary'] == SUMMARY)
        history.insert(0, dict(entry, at=datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')))
    return value


def differences(remote, plan):
    out = []
    for field in sorted(set(remote) | set(plan)):
        if remote.get(field) == plan.get(field):
            continue
        if field == 'lessons':
            changed = [(a, b) for a, b in zip(remote['lessons'], plan['lessons']) if a != b]
            if len(remote['lessons']) != len(plan['lessons']) or len(changed) != 1 or changed[0][0]['repository'] != REPOSITORY \
                    or {k for k in changed[0][0] if changed[0][0][k] != changed[0][1].get(k)} != {'revision', 'sha256'}:
                raise ValueError('A lesson reference other than the node-backpressure pin would change')
            out.append(f'lessons: {REPOSITORY} {changed[0][0]["revision"]} -> {changed[0][1]["revision"]}; others byte-identical')
        elif field == 'change_history':
            added = plan[field][:len(plan[field]) - len(remote.get(field, []))]
            if plan[field][len(added):] != remote.get(field, []):
                raise ValueError('Existing change history would change')
            out.append(f'change_history: added {[h["summary"] for h in added]}')
        else:
            raise ValueError('Unexpected course field would change: ' + field)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    subprocess.run([sys.executable, str(ROOT / 'tools/build-redesigned-git.py'), '--check', '--lesson', 'node-backpressure'], cwd=ROOT / 'tools', check=True)
    subprocess.run([sys.executable, str(ROOT / 'tools/build-redesigned-course-bundle.py'), '--check'], cwd=ROOT, check=True)
    _, ref, raw = prepared()
    endpoint = f'repos/{COURSE}/contents/course.json'
    current = gh(endpoint + '?ref=main')
    remote = json.loads(base64.b64decode(current['content']))
    plan = merge_course(remote, ref)
    print(f'Live course.json blob {current["sha"][:12]}, {len(remote["lessons"])} lessons', flush=True)
    print(f'Prepared {REPOSITORY}@{ref["revision"]} sha256 {hashlib.sha256(raw).hexdigest()}', flush=True)
    for line in differences(remote, plan):
        print('DIFF ' + line, flush=True)
    tag = gh(f'repos/{REPOSITORY}/git/ref/tags/{ref["revision"]}', optional=True)
    print(f'Immutable tag {REPOSITORY}@{ref["revision"]}: {"exists" if tag else "not published yet"}', flush=True)
    if not args.publish:
        print('PLAN ONLY: nothing was written.', flush=True)
        return
    user = gh('user')
    if (user['login'], user['id']) != ('jhs512', 4741844):
        raise ValueError('Unexpected publication account')
    coding.publish_lesson(dict(OLD, repository=REPOSITORY), ref, raw, 'Turn off code flow for the await-drain step')
    for _ in range(3):
        current = gh(endpoint + '?ref=main')
        remote = json.loads(base64.b64decode(current['content']))
        merged = merge_course(remote, ref)
        if merged == remote:
            break
        differences(remote, merged)
        body = (json.dumps(merged, ensure_ascii=False, indent=2) + '\n').encode()
        try:
            result = publish_gate.gated_put(gh, endpoint, 'PUT', dict(
                message='Pin node-backpressure-2 (code flow off for the await-drain step)', branch='main',
                sha=current['sha'], content=base64.b64encode(body).decode('ascii')))
        except RuntimeError as error:
            if '409' in str(error):
                continue
            raise
        if base64.b64decode(gh(endpoint + '?ref=' + result['commit']['sha'])['content']) != body:
            raise ValueError('Course commit differs from scoped merge')
        print(f'Course commit {result["commit"]["sha"]}', flush=True)
        break
    else:
        raise ValueError('Concurrent course changes prevented publication')
    tagged = base64.b64decode(gh(f'repos/{REPOSITORY}/contents/lesson.json?ref={ref["revision"]}')['content'])
    if tagged != raw:
        raise ValueError('Lesson tag readback differs')
    old = base64.b64decode(gh(f'repos/{REPOSITORY}/contents/lesson.json?ref={OLD["revision"]}')['content'])
    if hashlib.sha256(old).hexdigest() != OLD['sha256']:
        raise ValueError('The old tag no longer holds the old lesson')
    live = gh(endpoint + '?ref=main')
    actual_raw = base64.b64decode(live['content'])
    actual = json.loads(actual_raw)
    if next(r for r in actual['lessons'] if r['repository'] == REPOSITORY) != ref:
        raise ValueError('Live course reference differs from the bundle')
    print(f'VERIFIED {COURSE} ({len(actual["lessons"])} live lessons, blob {live["sha"][:12]}), '
          f'course.json sha256 {hashlib.sha256(actual_raw).hexdigest()}', flush=True)


if __name__ == '__main__':
    main()
