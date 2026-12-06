"""Publish only the verified JDK security lessons (issue #21): hash-and-equality, password-and-signatures.

Plan by default: checks the local build, reads the live Java course and prints the scoped merge
without writing anything. Existing immutable tags are never moved. The live course is read and
merged with a contents SHA so unrelated newer lessons and metadata survive. The two new references
are placed right after java-crud, and the course scope_note is updated to mention them.

The lessons run on the existing `java` runtime (JDK 25 single file) with JDK algorithms only, so
no player release is needed.

  python tools/publish-jdk-security-lessons.py              # plan (read-only)
  python tools/publish-jdk-security-lessons.py --publish    # immutable lesson tags + scoped course merge
  python tools/publish-jdk-security-lessons.py --verify-only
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
KEYS = ('hash-and-equality', 'password-and-signatures')
ANCHOR = 'java-crud'
SUMMARY = '보안 기초 수업 두 개를 추가했어요.'
# The live scope_note is kept by publication, not by the catalog. Add the security phrase to the
# exact text the #29 web-server publication left; any other live text stops the merge.
LIVE_SCOPE_BEFORE = ('현재 Java·Git·터미널·화면 기초와 Docker·nginx 웹서버·MySQL·PostgreSQL·H2·객체지향 원리 실습을 제공해요. '
                     'Spring Boot·JPA·Spring Security는 후속 확장으로 계획하고 있어요. React·Tailwind는 기초만 다뤄요.')
LIVE_SCOPE_AFTER = ('현재 Java·Git·터미널·화면 기초와 Docker·nginx 웹서버·MySQL·PostgreSQL·H2·객체지향 원리 실습, '
                    '해시·비밀번호 저장·서명 같은 JDK 보안 기초를 제공해요. '
                    'Spring Boot·JPA·Spring Security는 후속 확장으로 계획하고 있어요. React·Tailwind는 기초만 다뤄요.')
spec = importlib.util.spec_from_file_location('security_content_publisher', ROOT / 'tools/publish-redesigned-courses.py')
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)
gh = publisher.gh


def prepared():
    course = json.loads((ROOT / 'courses/redesigned-courses/java-backend.json').read_text(encoding='utf-8'))
    rows = []
    for key in KEYS:
        ref = next(r for r in course['lessons'] if r['repository'] == PREFIX + key)
        raw = (ROOT / 'courses/redesigned' / f'{key}.json').read_bytes()
        lesson = json.loads(raw)
        if hashlib.sha256(raw).hexdigest() != ref['sha256'] or lesson['id'] != ref['id'] or lesson['revision'] != ref['revision']:
            raise ValueError('Prepared lesson identity/hash differs: ' + key)
        if any(t.get('language') not in (None, 'java') for t in lesson['tasks']):
            raise ValueError('The security lessons must run on the existing java runtime: ' + key)
        rows.append((ref, raw))
    if len({r['id'] for r, _ in rows}) != len(KEYS):
        raise ValueError('Duplicate security lesson identities')
    return course, rows


def merge_course(remote, local):
    if remote.get('repository') != COURSE or remote.get('id') != local['id']:
        raise ValueError('Unexpected course identity')
    value = copy.deepcopy(remote)
    new = [next(r for r in local['lessons'] if r['repository'] == PREFIX + k) for k in KEYS]
    by_repo = {r['repository']: r for r in new}
    if len({r['repository'] for r in remote['lessons']}) != len(remote['lessons']):
        raise ValueError('Duplicate live repositories')
    for ref in remote['lessons']:
        if ref['repository'] in by_repo and ref != by_repo[ref['repository']]:
            raise ValueError('Concurrent security reference differs: ' + ref['repository'])
    existing = copy.deepcopy([r for r in remote['lessons'] if r['repository'] not in by_repo])
    if {r['id'] for r in existing} & {r['id'] for r in new}:
        raise ValueError('Security lesson ID collides with a live lesson')
    at = next(i for i, r in enumerate(existing) if r['repository'] == PREFIX + ANCHOR) + 1
    value['lessons'] = existing[:at] + copy.deepcopy(new) + existing[at:]
    ids = {r['id'] for r in value['lessons']}
    if any(p not in ids for r in new for p in r.get('prerequisites', [])):
        raise ValueError('Live course lacks a required security prerequisite')
    categories = value.setdefault('categories', [])
    for ref in new:
        if ref.get('category') and not any(c['id'] == ref['category'] for c in categories):
            categories.append(copy.deepcopy(next(c for c in local['categories'] if c['id'] == ref['category'])))
    previews = value.setdefault('lesson_previews', {})
    for ref in new:
        preview = local['lesson_previews'][ref['id']]
        if ref['id'] in previews and previews[ref['id']] != preview:
            raise ValueError('Concurrent security preview differs')
        previews[ref['id']] = copy.deepcopy(preview)
    if value.get('scope_note') not in (LIVE_SCOPE_BEFORE, LIVE_SCOPE_AFTER):
        raise ValueError('Live scope_note is not the expected #29 text; review it before publishing')
    value['scope_note'] = LIVE_SCOPE_AFTER
    history = value.setdefault('change_history', [])
    if not any(h.get('summary') == SUMMARY for h in history):
        entry = next(h for h in json.loads((ROOT / 'tools/redesigned_courses/release.json').read_text(encoding='utf-8'))['course_changes']['java']
                     if h['summary'] == SUMMARY)
        history.insert(0, dict(entry, at=datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')))
    return value


def verify_lessons(rows):
    for ref, raw in rows:
        data = gh(f'repos/{ref["repository"]}/contents/lesson.json?ref={ref["revision"]}')
        if base64.b64decode(data['content']) != raw:
            raise ValueError('Immutable security lesson differs: ' + ref['repository'])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('--publish', action='store_true')
    actions.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    for key in KEYS:
        subprocess.run([sys.executable, str(ROOT / 'tools/build-redesigned-git.py'), '--check', '--lesson', key], cwd=ROOT / 'tools', check=True)
    subprocess.run([sys.executable, str(ROOT / 'tools/build-redesigned-course-bundle.py'), '--check'], cwd=ROOT, check=True)
    local, rows = prepared()
    endpoint = f'repos/{COURSE}/contents/course.json'
    current = gh(endpoint + '?ref=main')
    remote = json.loads(base64.b64decode(current['content']))
    plan = merge_course(remote, local)
    added = [r for r in plan['lessons'] if r['repository'] not in {x['repository'] for x in remote['lessons']}]
    at = [r['repository'] for r in plan['lessons']].index(PREFIX + KEYS[0])
    for ref, raw in rows:
        print(f'Prepared {ref["repository"]}@{ref["revision"]} sha256 {hashlib.sha256(raw).hexdigest()}', flush=True)
    print(f'Live course {len(remote["lessons"])} -> {len(plan["lessons"])} lessons; new: {[r["repository"] for r in added]}; '
          f'placed at {at + 1} after {plan["lessons"][at - 1]["repository"]}; other live references preserved', flush=True)
    print(f'scope_note: {"unchanged" if remote.get("scope_note") == plan["scope_note"] else "updated"}', flush=True)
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
            payload = dict(message='Publish the verified JDK security lessons', branch='main', sha=current['sha'],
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
            break
        else:
            raise ValueError('Concurrent course changes prevented publication')
    verify_lessons(rows)
    actual = json.loads(base64.b64decode(gh(endpoint + '?ref=main')['content']))
    expected = {ref['repository']: ref for ref, _ in rows}
    if {r['repository']: r for r in actual['lessons'] if r['repository'] in expected} != expected:
        raise ValueError('Live course security references differ')
    order = [r['repository'] for r in actual['lessons']]
    if order.index(PREFIX + KEYS[0]) != order.index(PREFIX + ANCHOR) + 1 or order.index(PREFIX + KEYS[1]) != order.index(PREFIX + KEYS[0]) + 1:
        raise ValueError('Live course does not place the security lessons right after ' + ANCHOR)
    for ref, _ in rows:
        if actual['lesson_previews'].get(ref['id']) != local['lesson_previews'][ref['id']]:
            raise ValueError('Live security preview differs')
    print('VERIFIED ' + COURSE + f' ({len(actual["lessons"])} live lessons)', flush=True)


if __name__ == '__main__':
    main()
