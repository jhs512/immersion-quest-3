"""Publish only the verified HTTP reuse and cache lesson (issue #31 lesson A): http-reuse-cache.

Plan by default: checks the local build, reads the live Java course and prints the scoped merge
without writing anything. Existing immutable tags are never moved. The live course is read and
merged with a contents SHA so unrelated newer lessons and metadata survive. The new reference is
placed right after network-http, the course scope_note gains one phrase, and one change-history
entry is added. The plan prints every top-level difference so a reviewer can see that nothing else
moves.

The lesson runs on the existing `java` runtime (JDK 25 single file, JDK HttpServer/HttpClient on a
loopback port), so no player release is needed. publish_file still applies the library-set
require_publishable gate before writing lesson.json.

  python tools/publish-http-reuse-cache-lesson.py              # plan (read-only)
  python tools/publish-http-reuse-cache-lesson.py --publish    # immutable lesson tag + scoped course merge
  python tools/publish-http-reuse-cache-lesson.py --verify-only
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
# Every contents write passes the publish gate first (tools/library_sets/support.py gated_put).
import importlib.util as _gate_util
_gate_spec = _gate_util.spec_from_file_location('library_set_support', __import__('pathlib').Path(__file__).resolve().parent / 'library_sets/support.py')
publish_gate = _gate_util.module_from_spec(_gate_spec)
_gate_spec.loader.exec_module(publish_gate)

ROOT = Path(__file__).resolve().parents[1]
COURSE = 'jhs512/mq3-course-redesigned-java-backend'
PREFIX = 'jhs512/mq3-lesson-redesigned-'
KEY = 'http-reuse-cache'
ANCHOR = 'network-http'
SUMMARY = 'HTTP 연결 재사용과 캐시 검증 수업을 추가했어요.'
# The live scope_note is kept by publication, not by the catalog. Add one phrase after the JDK
# security phrase the #21 publication left; a live text without exactly one such place stops the merge.
SCOPE_FROM = 'JDK 보안 기초를 제공해요.'
SCOPE_TO = 'JDK 보안 기초, HTTP 연결 재사용과 캐시 검증을 제공해요.'
spec = importlib.util.spec_from_file_location('http_cache_content_publisher', ROOT / 'tools/publish-redesigned-courses.py')
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)
gh = publisher.gh


def prepared():
    course = json.loads((ROOT / 'courses/redesigned-courses/java-backend.json').read_text(encoding='utf-8'))
    ref = next(r for r in course['lessons'] if r['repository'] == PREFIX + KEY)
    raw = (ROOT / 'courses/redesigned' / f'{KEY}.json').read_bytes()
    lesson = json.loads(raw)
    if hashlib.sha256(raw).hexdigest() != ref['sha256'] or lesson['id'] != ref['id'] or lesson['revision'] != ref['revision']:
        raise ValueError('Prepared lesson identity/hash differs: ' + KEY)
    if any(t.get('language') not in (None, 'java') or t.get('libraries') for t in lesson['tasks']):
        raise ValueError('The HTTP lesson must run on the existing java runtime without library sets')
    return course, ref, raw


def scope(note):
    if SCOPE_TO in note:
        return note
    if note.count(SCOPE_FROM) != 1:
        raise ValueError('Live scope_note has no single JDK security phrase to extend; review it before publishing')
    return note.replace(SCOPE_FROM, SCOPE_TO)


def merge_course(remote, local):
    if remote.get('repository') != COURSE or remote.get('id') != local['id']:
        raise ValueError('Unexpected course identity')
    value = copy.deepcopy(remote)
    new = next(r for r in local['lessons'] if r['repository'] == PREFIX + KEY)
    if len({r['repository'] for r in remote['lessons']}) != len(remote['lessons']):
        raise ValueError('Duplicate live repositories')
    for ref in remote['lessons']:
        if ref['repository'] == new['repository'] and ref != new:
            raise ValueError('Concurrent HTTP lesson reference differs')
    existing = copy.deepcopy([r for r in remote['lessons'] if r['repository'] != new['repository']])
    if new['id'] in {r['id'] for r in existing}:
        raise ValueError('HTTP lesson ID collides with a live lesson')
    at = next(i for i, r in enumerate(existing) if r['repository'] == PREFIX + ANCHOR) + 1
    value['lessons'] = existing[:at] + [copy.deepcopy(new)] + existing[at:]
    ids = {r['id'] for r in value['lessons']}
    if any(p not in ids for p in new.get('prerequisites', [])):
        raise ValueError('Live course lacks a required prerequisite of the HTTP lesson')
    if new.get('category') and not any(c['id'] == new['category'] for c in value.get('categories', [])):
        raise ValueError('Live course lacks the category of the HTTP lesson')
    previews = value.setdefault('lesson_previews', {})
    preview = local['lesson_previews'][new['id']]
    if new['id'] in previews and previews[new['id']] != preview:
        raise ValueError('Concurrent HTTP preview differs')
    previews[new['id']] = copy.deepcopy(preview)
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
            if not same:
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
        raise ValueError('Immutable HTTP lesson differs: ' + ref['repository'])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('--publish', action='store_true')
    actions.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    subprocess.run([sys.executable, str(ROOT / 'tools/build-redesigned-git.py'), '--check', '--lesson', KEY], cwd=ROOT / 'tools', check=True)
    subprocess.run([sys.executable, str(ROOT / 'tools/build-redesigned-course-bundle.py'), '--check'], cwd=ROOT, check=True)
    local, ref, raw = prepared()
    endpoint = f'repos/{COURSE}/contents/course.json'
    current = gh(endpoint + '?ref=main')
    remote = json.loads(base64.b64decode(current['content']))
    plan = merge_course(remote, local)
    order = [r['repository'] for r in plan['lessons']]
    at = order.index(PREFIX + KEY)
    print(f'Live course.json blob {current["sha"][:12]}, {len(remote["lessons"])} -> {len(plan["lessons"])} lessons', flush=True)
    print(f'Prepared {ref["repository"]}@{ref["revision"]} sha256 {hashlib.sha256(raw).hexdigest()}', flush=True)
    print(f'Placed at {at + 1} after {order[at - 1]}', flush=True)
    for line in differences(remote, plan):
        print('DIFF ' + line, flush=True)
    state = gh(f'repos/{ref["repository"]}/git/ref/tags/{ref["revision"]}', optional=True)
    print(f'Immutable tag {ref["repository"]}@{ref["revision"]}: {"exists" if state else "not published yet"}', flush=True)
    if not args.publish and not args.verify_only:
        print('PLAN ONLY: nothing was written.', flush=True)
        return
    user = gh('user')
    if (user['login'], user['id']) != ('jhs512', 4741844):
        raise ValueError('Unexpected publication account')
    if args.publish:
        publisher.publish_file(ref['repository'], 'lesson.json', raw, ref['revision'])
        for _ in range(3):
            current = gh(endpoint + '?ref=main')
            remote = json.loads(base64.b64decode(current['content']))
            merged = merge_course(remote, local)
            if merged == remote:
                break
            differences(remote, merged)
            payload = dict(message='Publish the verified HTTP reuse and cache lesson', branch='main', sha=current['sha'],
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
    verify_lesson(ref, raw)
    live = gh(endpoint + '?ref=main')
    actual_raw = base64.b64decode(live['content'])
    actual = json.loads(actual_raw)
    if next(r for r in actual['lessons'] if r['repository'] == ref['repository']) != ref:
        raise ValueError('Live course HTTP reference differs')
    order = [r['repository'] for r in actual['lessons']]
    if order.index(PREFIX + KEY) != order.index(PREFIX + ANCHOR) + 1:
        raise ValueError('Live course does not place the HTTP lesson right after ' + ANCHOR)
    if actual['lesson_previews'].get(ref['id']) != local['lesson_previews'][ref['id']]:
        raise ValueError('Live HTTP preview differs')
    if SCOPE_TO not in actual.get('scope_note', ''):
        raise ValueError('Live scope_note lacks the HTTP phrase')
    print(f'VERIFIED {COURSE} ({len(actual["lessons"])} live lessons), course.json sha256 {hashlib.sha256(actual_raw).hexdigest()}', flush=True)


if __name__ == '__main__':
    main()
