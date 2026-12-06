"""Publish only the verified issue #30 infra lessons: web-proxy-operations and docker-resource-limits.

Plan by default: checks the local build, runs the require_publishable gate on each lesson file, reads
the live Java course and prints the scoped merge without writing anything. Existing immutable tags
are never moved. The live course is read again right before the write and merged with its contents
SHA, so lessons other workers published in between survive. The two references go right after their
anchors (web-name-routing, docker-compose-db); every existing reference keeps its bytes and its
relative order. The scope_note gains one phrase before its first 「…를/을 제공해요.」; any other shape
of the live text stops the merge. One change-history line is added.

Both lessons run Compose steps on the existing `docker` runtime (task schema 2, no library set), so
no app release is needed. require_publishable still runs, here and again in publish_file.

  python tools/publish-infra-deep-lessons.py              # plan (read-only)
  python tools/publish-infra-deep-lessons.py --publish    # immutable lesson tags + scoped course merge
  python tools/publish-infra-deep-lessons.py --verify-only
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

ROOT = Path(__file__).resolve().parents[1]
COURSE = 'jhs512/mq3-course-redesigned-java-backend'
PREFIX = 'jhs512/mq3-lesson-redesigned-'
PLACES = {'web-proxy-operations': 'web-name-routing', 'docker-resource-limits': 'docker-compose-db'}
KEYS = tuple(PLACES)
SUMMARY = 'Nginx 운영 설정 수업과 컨테이너 자원 한도 수업을 추가했어요.'
PHRASE = 'nginx 운영 설정과 컨테이너 자원 한도'
spec = importlib.util.spec_from_file_location('infra_deep_content_publisher', ROOT / 'tools/publish-redesigned-courses.py')
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)
gh = publisher.gh
library_sets = publisher.library_sets


def scope_with_phrase(text):
    """The live scope_note with PHRASE as the last item before its single 「를/을 제공해요.」."""
    if not isinstance(text, str):
        raise ValueError('Live scope_note is missing')
    if PHRASE in text:
        return text
    found = list(re.finditer(r'(?:를|을) 제공해요\.', text))
    if len(found) != 1 or 'nginx 웹서버' not in text:
        raise ValueError('Live scope_note has an unknown shape; review it before publishing')
    at = found[0]
    return text[:at.start()] + ', ' + PHRASE + '를 제공해요.' + text[at.end():]


def prepared():
    course = json.loads((ROOT / 'courses/redesigned-courses/java-backend.json').read_text(encoding='utf-8'))
    rows = []
    for key in KEYS:
        ref = next(r for r in course['lessons'] if r['repository'] == PREFIX + key)
        raw = (ROOT / 'courses/redesigned' / f'{key}.json').read_bytes()
        lesson = json.loads(raw)
        if hashlib.sha256(raw).hexdigest() != ref['sha256'] or lesson['id'] != ref['id'] or lesson['revision'] != ref['revision']:
            raise ValueError('Prepared lesson identity/hash differs: ' + key)
        for task in lesson['tasks']:
            if task.get('language') != 'docker' or task.get('libraries'):
                raise ValueError('The #30 lessons run Compose steps on the docker runtime only: ' + key)
        rows.append((ref, raw))
    return course, rows


def merge_course(remote, local):
    if remote.get('repository') != COURSE or remote.get('id') != local['id']:
        raise ValueError('Unexpected course identity')
    value = copy.deepcopy(remote)
    new = {k: next(r for r in local['lessons'] if r['repository'] == PREFIX + k) for k in KEYS}
    by_repo = {r['repository']: r for r in new.values()}
    if len({r['repository'] for r in remote['lessons']}) != len(remote['lessons']):
        raise ValueError('Duplicate live repositories')
    for ref in remote['lessons']:
        if ref['repository'] in by_repo and ref != by_repo[ref['repository']]:
            raise ValueError('Concurrent #30 reference differs: ' + ref['repository'])
    lessons = copy.deepcopy([r for r in remote['lessons'] if r['repository'] not in by_repo])
    if {r['id'] for r in lessons} & {r['id'] for r in new.values()}:
        raise ValueError('A #30 lesson ID collides with a live lesson')
    for key, anchor in PLACES.items():
        at = next(i for i, r in enumerate(lessons) if r['repository'] == PREFIX + anchor) + 1
        lessons.insert(at, copy.deepcopy(new[key]))
    value['lessons'] = lessons
    ids = {r['id'] for r in value['lessons']}
    if any(p not in ids for r in new.values() for p in r.get('prerequisites', [])):
        raise ValueError('Live course lacks a required #30 prerequisite')
    categories = value.setdefault('categories', [])
    for ref in new.values():
        if ref.get('category') and not any(c['id'] == ref['category'] for c in categories):
            categories.append(copy.deepcopy(next(c for c in local['categories'] if c['id'] == ref['category'])))
    previews = value.setdefault('lesson_previews', {})
    for ref in new.values():
        preview = local['lesson_previews'][ref['id']]
        if ref['id'] in previews and previews[ref['id']] != preview:
            raise ValueError('Concurrent #30 preview differs')
        previews[ref['id']] = copy.deepcopy(preview)
    value['scope_note'] = scope_with_phrase(value.get('scope_note'))
    history = value.setdefault('change_history', [])
    if not any(h.get('summary') == SUMMARY for h in history):
        entry = next(h for h in json.loads((ROOT / 'tools/redesigned_courses/release.json').read_text(encoding='utf-8'))['course_changes']['java']
                     if h['summary'] == SUMMARY)
        history.insert(0, dict(entry, at=datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')))
    return value


def scoped_difference(remote, merged):
    """Everything the merge changes, so the plan shows that nothing else moves."""
    added = {r['repository'] for r in merged['lessons']} - {r['repository'] for r in remote['lessons']}
    if added - {PREFIX + k for k in KEYS}:
        raise ValueError('The merge adds an unexpected lesson')
    kept = [r for r in merged['lessons'] if r['repository'] not in added]
    if kept != remote['lessons']:
        raise ValueError('The merge would change an existing live reference or its order')
    changed = sorted(k for k in set(remote) | set(merged) if remote.get(k) != merged.get(k))
    allowed = {'lessons', 'lesson_previews', 'categories', 'scope_note', 'change_history'}
    if set(changed) - allowed:
        raise ValueError(f'The merge changes unexpected course fields: {sorted(set(changed) - allowed)}')
    if {k: v for k, v in merged['lesson_previews'].items() if k in remote['lesson_previews']} != remote['lesson_previews']:
        raise ValueError('The merge would change an existing lesson preview')
    if merged['categories'] != remote['categories']:
        raise ValueError('The merge would change the categories')
    if merged['change_history'][1:] != remote['change_history'] and merged['change_history'] != remote['change_history']:
        raise ValueError('The merge would rewrite existing change history')
    return sorted(added), changed


def verify_lessons(rows):
    for ref, raw in rows:
        data = gh(f'repos/{ref["repository"]}/contents/lesson.json?ref={ref["revision"]}')
        if base64.b64decode(data['content']) != raw:
            raise ValueError('Immutable #30 lesson differs: ' + ref['repository'])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('--publish', action='store_true')
    actions.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    for key in KEYS:
        subprocess.run([sys.executable, str(ROOT / 'tools/build-redesigned-git.py'), '--check', '--lesson', key], cwd=ROOT / 'tools', check=True)
    subprocess.run([sys.executable, str(ROOT / 'tools/build-redesigned-course-bundle.py'), '--check'], cwd=ROOT / 'tools', check=True)
    local, rows = prepared()
    for ref, raw in rows:
        # The same gate publish_file applies; checked first so a plan already shows the result.
        tag = library_sets.require_publishable('lesson.json', raw, gh)
        reason = f'the supported app releases {", ".join(tag)} accept it' if tag else 'no library set and lesson schema within the baseline'
        print(f'require_publishable {ref["repository"]}: passed ({reason})', flush=True)
    endpoint = f'repos/{COURSE}/contents/course.json'
    current = gh(endpoint + '?ref=main')
    remote = json.loads(base64.b64decode(current['content']))
    plan = merge_course(remote, local)
    added, changed = scoped_difference(remote, plan)
    order = [r['repository'] for r in plan['lessons']]
    for ref, raw in rows:
        print(f'Prepared {ref["repository"]}@{ref["revision"]} sha256 {hashlib.sha256(raw).hexdigest()}', flush=True)
    print(f'Live course {current["sha"][:8]} {len(remote["lessons"])} -> {len(plan["lessons"])} lessons; new: {added}', flush=True)
    for key in KEYS:
        at = order.index(PREFIX + key)
        print(f'  {key} at {at + 1} after {order[at - 1].removeprefix(PREFIX)}, before {order[at + 1].removeprefix(PREFIX) if at + 1 < len(order) else "-"}', flush=True)
    print(f'Changed course fields: {changed}; other live references, previews and categories preserved', flush=True)
    print(f'scope_note: {plan["scope_note"]}', flush=True)
    print(f'change_history[0]: {plan["change_history"][0]["summary"]}', flush=True)
    for ref, _ in rows:
        state = gh(f'repos/{ref["repository"]}/git/ref/tags/{ref["revision"]}', optional=True)
        print(f'Immutable tag {ref["repository"]}@{ref["revision"]}: {"exists" if state else "not published yet"}', flush=True)
    if not args.publish and not args.verify_only:
        print('PLAN ONLY: nothing was written.', flush=True)
        return
    user = gh('user')
    if (user['login'], user['id']) != ('jhs512', 4741844):
        raise ValueError('Unexpected publication account')
    if args.publish:
        for ref, raw in rows:
            publisher.publish_file(ref['repository'], 'lesson.json', raw, ref['revision'])
        for _ in range(3):
            current = gh(endpoint + '?ref=main')
            remote = json.loads(base64.b64decode(current['content']))
            merged = merge_course(remote, local)
            if merged == remote:
                break
            scoped_difference(remote, merged)
            payload = dict(message='Publish the verified #30 infra lessons (nginx operations, container resource limits)', branch='main',
                           sha=current['sha'],
                           content=base64.b64encode((json.dumps(merged, ensure_ascii=False, indent=2) + '\n').encode()).decode())
            try:
                result = library_sets.gated_put(gh, endpoint, 'PUT', payload)
            except RuntimeError as error:
                if '409' in str(error):
                    continue
                raise
            committed = gh(endpoint + '?ref=' + result['commit']['sha'])
            if json.loads(base64.b64decode(committed['content'])) != merged:
                raise ValueError('Course commit differs from scoped merge')
            print(f'Committed course.json {result["commit"]["sha"]}', flush=True)
            break
        else:
            raise ValueError('Concurrent course changes prevented publication')
    verify_lessons(rows)
    live = gh(endpoint + '?ref=main')
    raw = base64.b64decode(live['content'])
    actual = json.loads(raw)
    expected = {ref['repository']: ref for ref, _ in rows}
    if {r['repository']: r for r in actual['lessons'] if r['repository'] in expected} != expected:
        raise ValueError('Live course #30 reference differs')
    order = [r['repository'] for r in actual['lessons']]
    for key, anchor in PLACES.items():
        if order.index(PREFIX + key) != order.index(PREFIX + anchor) + 1:
            raise ValueError(f'Live course does not place {key} right after {anchor}')
    for ref, _ in rows:
        if actual['lesson_previews'].get(ref['id']) != local['lesson_previews'][ref['id']]:
            raise ValueError('Live #30 preview differs')
    if PHRASE not in actual.get('scope_note', ''):
        raise ValueError('Live scope_note lacks the #30 phrase')
    print(f'VERIFIED {COURSE} ({len(actual["lessons"])} live lessons, commit {live["sha"][:12]}, '
          f'course.json sha256 {hashlib.sha256(raw).hexdigest()})', flush=True)


if __name__ == '__main__':
    main()
