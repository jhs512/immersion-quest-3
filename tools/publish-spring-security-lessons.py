"""Publish only the verified Spring Security lessons (issue #27): spring-security-authn, spring-security-authz,
spring-security-browser.

Plan by default: checks the local build, checks that the latest public app release pins the
lessons' library set (require_publishable), reads the live Java course and prints the scoped merge
without writing anything. Existing immutable tags are never moved. The live course is read and
merged with a contents SHA so unrelated newer lessons and metadata survive. The three new references are
placed right after spring-rest-validation (authentication, authorization, browser security), and the course
scope_note gains only the Spring Security phrase.

Every step runs as `java_libraries` with the compiled Spring sets `spring-boot-web` + `spring-boot-security`. An app that does not
pin a set rejects the whole course, so publication stops unless the latest public release pins it
(tools/library_sets/support.py). publish_file applies the same gate again. The lessons are schema 2.

  python tools/publish-spring-security-lessons.py              # plan (read-only)
  python tools/publish-spring-security-lessons.py --publish    # immutable lesson tags + scoped course merge
  python tools/publish-spring-security-lessons.py --verify-only
"""
import argparse
import base64
import copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
COURSE = 'jhs512/mq3-course-redesigned-java-backend'
PREFIX = 'jhs512/mq3-lesson-redesigned-'
KEYS = ('spring-security-authn', 'spring-security-authz', 'spring-security-browser')
ANCHOR = 'spring-rest-validation'
SETS = {'spring-boot-web', 'spring-boot-security'}
SUMMARIES = ('Spring Security 인증·인가·브라우저 보안 수업 세 개를 추가했어요.',)
# The live scope_note is kept by publication, not by the catalog. Other publications may add their own
# phrase at the same time, so the Spring Security phrase is inserted once, right before the single closing
# 「…을/를 제공해요.」 of the first sentence. Any other change to the live text stops the merge.
PHRASE = 'Spring Security 인증·인가와 세션·CSRF·CORS'
SCOPE_CLOSING = re.compile(r'([을를]) 제공해요\. ')


def with_phrase(note):
    if not isinstance(note, str):
        raise ValueError('Live scope_note is missing')
    if PHRASE in note:
        return note
    if len(SCOPE_CLOSING.findall(note)) != 1 or not note.startswith('현재 '):
        raise ValueError('Live scope_note is not the known 「현재 …을/를 제공해요.」 text; review it before publishing')
    return SCOPE_CLOSING.sub(', ' + PHRASE + '를 제공해요. ', note, count=1)


spec = importlib.util.spec_from_file_location('spring_security_content_publisher', ROOT / 'tools/publish-redesigned-courses.py')
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)
gh = publisher.gh
library_sets = publisher.library_sets


def prepared():
    course = json.loads((ROOT / 'courses/redesigned-courses/java-backend.json').read_text(encoding='utf-8'))
    rows = []
    for key in KEYS:
        ref = next(r for r in course['lessons'] if r['repository'] == PREFIX + key)
        raw = (ROOT / 'courses/redesigned' / f'{key}.json').read_bytes()
        lesson = json.loads(raw)
        if hashlib.sha256(raw).hexdigest() != ref['sha256'] or lesson['id'] != ref['id'] or lesson['revision'] != ref['revision']:
            raise ValueError('Prepared lesson identity/hash differs: ' + key)
        # Schema 4 or older, so the older public app (build.203) still accepts the course.
        if lesson.get('schema_version', 1) > 4:
            raise ValueError('The Spring Security lessons must stay at lesson schema 4 or older: ' + key)
        for task in lesson['tasks']:
            if task.get('language') != 'java_libraries':
                raise ValueError('The Spring Security lessons run as compiled Spring steps only: ' + key)
            if set(task.get('libraries', [])) != SETS:
                raise ValueError('The Spring Security lessons use exactly the spring-boot-web and spring-boot-security sets: ' + key)
        rows.append((ref, raw))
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
            raise ValueError('Concurrent Spring Security reference differs: ' + ref['repository'])
    existing = copy.deepcopy([r for r in remote['lessons'] if r['repository'] not in by_repo])
    if {r['id'] for r in existing} & {r['id'] for r in new}:
        raise ValueError('Spring Security lesson ID collides with a live lesson')
    at = next(i for i, r in enumerate(existing) if r['repository'] == PREFIX + ANCHOR) + 1
    value['lessons'] = existing[:at] + copy.deepcopy(new) + existing[at:]
    ids = {r['id'] for r in value['lessons']}
    if any(p not in ids for r in new for p in r.get('prerequisites', [])):
        raise ValueError('Live course lacks a required Spring Security prerequisite')
    categories = value.setdefault('categories', [])
    for ref in new:
        if ref.get('category') and not any(c['id'] == ref['category'] for c in categories):
            categories.append(copy.deepcopy(next(c for c in local['categories'] if c['id'] == ref['category'])))
    previews = value.setdefault('lesson_previews', {})
    for ref in new:
        preview = local['lesson_previews'][ref['id']]
        if ref['id'] in previews and previews[ref['id']] != preview:
            raise ValueError('Concurrent Spring Security preview differs')
        previews[ref['id']] = copy.deepcopy(preview)
    value['scope_note'] = with_phrase(value.get('scope_note'))
    history = value.setdefault('change_history', [])
    entries = json.loads((ROOT / 'tools/redesigned_courses/release.json').read_text(encoding='utf-8'))['course_changes']['java']
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')
    for summary in SUMMARIES:
        if not any(h.get('summary') == summary for h in history):
            entry = next(h for h in entries if h['summary'] == summary)
            history.insert(0, dict(entry, at=now))
    return value


def scoped_difference(remote, merged):
    """Everything the merge changes, so the plan shows that nothing else moves."""
    added = {r['repository'] for r in merged['lessons']} - {r['repository'] for r in remote['lessons']}
    kept = [r for r in merged['lessons'] if r['repository'] not in added]
    if kept != remote['lessons']:
        raise ValueError('The merge would change an existing live reference or its order')
    changed = sorted(k for k in set(remote) | set(merged) if remote.get(k) != merged.get(k))
    allowed = {'lessons', 'lesson_previews', 'categories', 'scope_note', 'change_history'}
    if set(changed) - allowed:
        raise ValueError(f'The merge changes unexpected course fields: {sorted(set(changed) - allowed)}')
    if {k: v for k, v in merged['lesson_previews'].items() if k in remote['lesson_previews']} != remote['lesson_previews']:
        raise ValueError('The merge would change an existing lesson preview')
    if merged['categories'][:len(remote['categories'])] != remote['categories']:
        raise ValueError('The merge would change an existing category')
    added_history = len(merged['change_history']) - len(remote['change_history'])
    if added_history not in (0, 1) or merged['change_history'][added_history:] != remote['change_history']:
        raise ValueError('The merge would rewrite existing change history')
    if any(h.get('summary') not in SUMMARIES for h in merged['change_history'][:added_history]):
        raise ValueError('The merge would add an unexpected change history entry')
    if merged.get('scope_note') != with_phrase(remote.get('scope_note')):
        raise ValueError('The merge changes scope_note beyond the Spring Security phrase')
    return sorted(added), changed


def verify_lessons(rows):
    for ref, raw in rows:
        data = gh(f'repos/{ref["repository"]}/contents/lesson.json?ref={ref["revision"]}')
        if base64.b64decode(data['content']) != raw:
            raise ValueError('Immutable Spring Security lesson differs: ' + ref['repository'])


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
        print(f'{ref["repository"]}: opens in the supported app releases {", ".join(tag or ["(every release)"])}', flush=True)
    endpoint = f'repos/{COURSE}/contents/course.json'
    current = gh(endpoint + '?ref=main')
    remote = json.loads(base64.b64decode(current['content']))
    plan = merge_course(remote, local)
    added, changed = scoped_difference(remote, plan)
    at = [r['repository'] for r in plan['lessons']].index(PREFIX + KEYS[0])
    for ref, raw in rows:
        print(f'Prepared {ref["repository"]}@{ref["revision"]} sha256 {hashlib.sha256(raw).hexdigest()}', flush=True)
    print(f'Live course {current["sha"][:8]} {len(remote["lessons"])} -> {len(plan["lessons"])} lessons; new: {added}; '
          f'placed at {at + 1} after {plan["lessons"][at - 1]["repository"]}; other live references preserved', flush=True)
    print(f'Changed course fields: {changed}', flush=True)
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
            scoped_difference(remote, merged)
            payload = dict(message='Publish the verified Spring Security lessons (#27)', branch='main', sha=current['sha'],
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
        raise ValueError('Live course Spring Security reference differs')
    order = [r['repository'] for r in actual['lessons']]
    if not (order.index(PREFIX + KEYS[0]) == order.index(PREFIX + ANCHOR) + 1
            and order.index(PREFIX + KEYS[1]) == order.index(PREFIX + KEYS[0]) + 1
            and order.index(PREFIX + KEYS[2]) == order.index(PREFIX + KEYS[1]) + 1):
        raise ValueError('Live course does not place the Spring Security lessons right after ' + ANCHOR)
    for ref, _ in rows:
        if actual['lesson_previews'].get(ref['id']) != local['lesson_previews'][ref['id']]:
            raise ValueError('Live Spring Security preview differs')
    if PHRASE not in actual.get('scope_note', ''):
        raise ValueError('Live scope_note lacks the Spring Security phrase')
    print(f'VERIFIED {COURSE} ({len(actual["lessons"])} live lessons, course.json sha256 {hashlib.sha256(raw).hexdigest()})', flush=True)


if __name__ == '__main__':
    main()
