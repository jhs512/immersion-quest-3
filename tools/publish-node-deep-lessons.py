"""Publish only the verified Node lessons of issue #33: node-event-loop and node-backpressure.

Plan by default: checks the local build, reads the live Java course and prints the scoped merge
without writing anything. Existing immutable tags are never moved. The live course is read and
merged with a contents SHA so unrelated newer lessons and metadata (for example another worker's
concurrent publication) survive. The two references are appended right after java-react (the last
live lesson when this was written), node-backpressure right after node-event-loop. The course
scope_note gains one phrase before its first 「…을/를 제공해요.」, and one change-history entry is
added. The plan prints every top-level difference and stops if any existing reference, preview or
history entry would change.

The lessons run on the existing `javascript` runtime (the player's Node, one main.js) with lesson
schema 2, so no player release is needed and older apps (build.203) can open them. publish_file
still applies the library-set and schema require_publishable gate before writing lesson.json.

  python tools/publish-node-deep-lessons.py              # plan (read-only)
  python tools/publish-node-deep-lessons.py --publish    # immutable lesson tags + scoped course merge
  python tools/publish-node-deep-lessons.py --verify-only
"""
import argparse
import base64
import copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
# Every contents write passes the publish gate first (tools/library_sets/support.py gated_put).
import importlib.util as _gate_util
_gate_spec = _gate_util.spec_from_file_location('library_set_support', __import__('pathlib').Path(__file__).resolve().parent / 'library_sets/support.py')
publish_gate = _gate_util.module_from_spec(_gate_spec)
_gate_spec.loader.exec_module(publish_gate)

ROOT = Path(__file__).resolve().parents[1]
COURSE = 'jhs512/mq3-course-redesigned-java-backend'
PREFIX = 'jhs512/mq3-lesson-redesigned-'
KEYS = ['node-event-loop', 'node-backpressure']
ANCHOR = 'java-react'
SUMMARY = 'Node 이벤트 루프와 역압 수업 2개를 추가했어요.'
SCOPE_PHRASE = ', Node 이벤트 루프와 역압·대기 상한'
SCOPE_END = re.compile(r'(?:을|를) 제공해요\.')
MAX_SCHEMA = 4  # build.203 and newer accept these lessons without an app change
spec = importlib.util.spec_from_file_location('node_deep_content_publisher', ROOT / 'tools/publish-redesigned-courses.py')
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)
gh = publisher.gh


def prepared():
    course = json.loads((ROOT / 'courses/redesigned-courses/java-backend.json').read_text(encoding='utf-8'))
    out = []
    for key in KEYS:
        ref = next(r for r in course['lessons'] if r['repository'] == PREFIX + key)
        raw = (ROOT / 'courses/redesigned' / f'{key}.json').read_bytes()
        lesson = json.loads(raw)
        if hashlib.sha256(raw).hexdigest() != ref['sha256'] or lesson['id'] != ref['id'] or lesson['revision'] != ref['revision']:
            raise ValueError('Prepared lesson identity/hash differs: ' + key)
        if any(t.get('language') != 'javascript' or t.get('libraries') for t in lesson['tasks']):
            raise ValueError('The Node lessons must run on the existing javascript runtime without library sets')
        if lesson.get('schema_version', 1) > MAX_SCHEMA:
            raise ValueError(f'{key} uses lesson schema {lesson["schema_version"]}; stop and report before publishing')
        out.append((ref, raw))
    return course, out


def scope(note):
    if SCOPE_PHRASE.strip(', ') in note:
        return note
    found = list(SCOPE_END.finditer(note))
    if not found:
        raise ValueError('Live scope_note has no 「을/를 제공해요.」 to extend; review it before publishing')
    end = found[0]
    return note[:end.start()] + SCOPE_PHRASE + '을 제공해요.' + note[end.end():]


def merge_course(remote, local):
    if remote.get('repository') != COURSE or remote.get('id') != local['id']:
        raise ValueError('Unexpected course identity')
    if len({r['repository'] for r in remote['lessons']}) != len(remote['lessons']):
        raise ValueError('Duplicate live repositories')
    value = copy.deepcopy(remote)
    new = [next(r for r in local['lessons'] if r['repository'] == PREFIX + key) for key in KEYS]
    names = {r['repository'] for r in new}
    for ref in remote['lessons']:
        for item in new:
            if ref['repository'] == item['repository'] and ref != item:
                raise ValueError('Concurrent Node lesson reference differs: ' + item['repository'])
    existing = copy.deepcopy([r for r in remote['lessons'] if r['repository'] not in names])
    if {r['id'] for r in new} & {r['id'] for r in existing}:
        raise ValueError('Node lesson ID collides with a live lesson')
    at = next(i for i, r in enumerate(existing) if r['repository'] == PREFIX + ANCHOR) + 1
    value['lessons'] = existing[:at] + copy.deepcopy(new) + existing[at:]
    ids = {r['id'] for r in value['lessons']}
    for item in new:
        if any(p not in ids for p in item.get('prerequisites', [])):
            raise ValueError('Live course lacks a required prerequisite of ' + item['repository'])
        if item.get('category') and not any(c['id'] == item['category'] for c in value.get('categories', [])):
            raise ValueError('Live course lacks the category of ' + item['repository'])
    previews = value.setdefault('lesson_previews', {})
    for item in new:
        preview = local['lesson_previews'][item['id']]
        if item['id'] in previews and previews[item['id']] != preview:
            raise ValueError('Concurrent Node preview differs: ' + item['repository'])
        previews[item['id']] = copy.deepcopy(preview)
    value['scope_note'] = scope(value.get('scope_note', ''))
    history = value.setdefault('change_history', [])
    if not any(h.get('summary') == SUMMARY for h in history):
        entry = next(h for h in json.loads((ROOT / 'tools/redesigned_courses/release.json').read_text(encoding='utf-8'))['course_changes']['java']
                     if h['summary'] == SUMMARY)
        history.insert(0, dict(entry, at=datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')))
    return value


def differences(remote, plan):
    """Every top-level difference between the live course and the plan, so nothing else can move unseen."""
    out = []
    for field in sorted(set(remote) | set(plan)):
        if remote.get(field) == plan.get(field):
            continue
        if field == 'lessons':
            before = [r['repository'] for r in remote['lessons']]
            after = [r['repository'] for r in plan['lessons']]
            kept = [r for r in plan['lessons'] if r['repository'] in before]
            same = kept == remote['lessons']
            out.append(f'lessons: +{[r for r in after if r not in before]} -{[r for r in before if r not in after]}; '
                       f'existing references byte-identical and in the same order: {same}')
            if not same or any(r not in after for r in before):
                raise ValueError('An existing live lesson reference would change')
        elif field == 'lesson_previews':
            added = [k for k in plan[field] if k not in remote.get(field, {})]
            changed = [k for k in remote.get(field, {}) if plan[field].get(k) != remote[field][k]]
            out.append(f'lesson_previews: added {added}, changed {changed}')
            if changed:
                raise ValueError('An existing live preview would change')
        elif field == 'change_history':
            added = plan[field][:len(plan[field]) - len(remote.get(field, []))]
            if plan[field][len(added):] != remote.get(field, []):
                raise ValueError('Existing change history would change')
            out.append(f'change_history: added {[h["summary"] for h in added]}')
        elif field == 'scope_note':
            out.append(f'scope_note: {remote.get(field)!r} -> {plan.get(field)!r}')
        else:
            raise ValueError('Unexpected course field would change: ' + field)
    return out


def verify_lesson(ref, raw):
    data = gh(f'repos/{ref["repository"]}/contents/lesson.json?ref={ref["revision"]}')
    if base64.b64decode(data['content']) != raw:
        raise ValueError('Immutable Node lesson differs: ' + ref['repository'])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('--publish', action='store_true')
    actions.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    for key in KEYS:
        subprocess.run([sys.executable, str(ROOT / 'tools/build-redesigned-git.py'), '--check', '--lesson', key], cwd=ROOT / 'tools', check=True)
    subprocess.run([sys.executable, str(ROOT / 'tools/build-redesigned-course-bundle.py'), '--check'], cwd=ROOT, check=True)
    local, lessons = prepared()
    endpoint = f'repos/{COURSE}/contents/course.json'
    current = gh(endpoint + '?ref=main')
    remote = json.loads(base64.b64decode(current['content']))
    plan = merge_course(remote, local)
    order = [r['repository'] for r in plan['lessons']]
    print(f'Live course.json blob {current["sha"][:12]}, {len(remote["lessons"])} -> {len(plan["lessons"])} lessons', flush=True)
    for ref, raw in lessons:
        at = order.index(ref['repository'])
        print(f'Prepared {ref["repository"]}@{ref["revision"]} sha256 {hashlib.sha256(raw).hexdigest()}; '
              f'placed at {at + 1} after {order[at - 1]}', flush=True)
    for line in differences(remote, plan):
        print('DIFF ' + line, flush=True)
    for ref, _ in lessons:
        state = gh(f'repos/{ref["repository"]}/git/ref/tags/{ref["revision"]}', optional=True)
        print(f'Immutable tag {ref["repository"]}@{ref["revision"]}: {"exists" if state else "not published yet"}', flush=True)
    if not args.publish and not args.verify_only:
        print('PLAN ONLY: nothing was written.', flush=True)
        return
    user = gh('user')
    if (user['login'], user['id']) != ('jhs512', 4741844):
        raise ValueError('Unexpected publication account')
    if args.publish:
        for ref, raw in lessons:
            publisher.publish_file(ref['repository'], 'lesson.json', raw, ref['revision'])
        for _ in range(3):
            current = gh(endpoint + '?ref=main')
            remote = json.loads(base64.b64decode(current['content']))
            merged = merge_course(remote, local)
            if merged == remote:
                break
            differences(remote, merged)
            payload = dict(message='Publish the verified Node event loop and backpressure lessons', branch='main', sha=current['sha'],
                           content=base64.b64encode((json.dumps(merged, ensure_ascii=False, indent=2) + '\n').encode()).decode())
            try:
                result = publish_gate.gated_put(gh, endpoint, 'PUT', payload)
            except RuntimeError as error:
                if '409' in str(error):
                    continue
                raise
            committed = gh(endpoint + '?ref=' + result['commit']['sha'])
            if json.loads(base64.b64decode(committed['content'])) != merged:
                raise ValueError('Course commit differs from scoped merge')
            print(f'Course commit {result["commit"]["sha"]}', flush=True)
            break
        else:
            raise ValueError('Concurrent course changes prevented publication')
    for ref, raw in lessons:
        verify_lesson(ref, raw)
    live = gh(endpoint + '?ref=main')
    actual_raw = base64.b64decode(live['content'])
    actual = json.loads(actual_raw)
    order = [r['repository'] for r in actual['lessons']]
    previous = PREFIX + ANCHOR
    for ref, _ in lessons:
        if next(r for r in actual['lessons'] if r['repository'] == ref['repository']) != ref:
            raise ValueError('Live course reference differs: ' + ref['repository'])
        if order.index(ref['repository']) != order.index(previous) + 1:
            raise ValueError(f'Live course does not place {ref["repository"]} right after {previous}')
        if actual['lesson_previews'].get(ref['id']) != local['lesson_previews'][ref['id']]:
            raise ValueError('Live preview differs: ' + ref['repository'])
        previous = ref['repository']
    if SCOPE_PHRASE.strip(', ') not in actual.get('scope_note', ''):
        raise ValueError('Live scope_note lacks the Node phrase')
    print(f'VERIFIED {COURSE} ({len(actual["lessons"])} live lessons, blob {live["sha"][:12]}), '
          f'course.json sha256 {hashlib.sha256(actual_raw).hexdigest()}', flush=True)


if __name__ == '__main__':
    main()
