"""Publish only the three verified web-server lessons (issue #29) into the live Java course.

Plan by default: checks the local build, reads the live Java course and prints the scoped merge
without writing anything. Existing immutable tags, lesson IDs and other live references are never
moved. The live course is merged with a contents SHA so unrelated newer lessons and metadata
(web-todo-dom, react-todo, their previews, the live scope note) survive.

What the merge changes, and nothing else:
- the three lesson references, placed right after docker-network-ports in the order
  web-static-sites -> web-reverse-proxy -> web-name-routing, with their previews;
- the last scenario line of lesson 36 (docker-image-container), which previews this lesson flow,
  replaced only when the live line is still the known earlier preview text;
- `nginx 웹서버·` added after `Docker·` in the live scope note, only when it is the known text;
- one change-history entry from tools/redesigned_courses/release.json.

The lessons use only Compose checks that existing players already grade (schema 2), so no new
player feature is needed. --publish still requires the public player release and its source commit,
and checks that the released Compose grader sources are byte-identical to the verified ones.

  python tools/publish-web-server-lessons.py                       # plan (read-only)
  python tools/publish-web-server-lessons.py --publish --player-release <tag> --source-commit <sha>
  python tools/publish-web-server-lessons.py --verify-only --player-release <tag> --source-commit <sha>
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
SOURCE_REPO = 'jhs512/immersion-quest-3'
COURSE = 'jhs512/mq3-course-redesigned-java-backend'
PREFIX = 'jhs512/mq3-lesson-redesigned-'
KEYS = ('web-static-sites', 'web-reverse-proxy', 'web-name-routing')
ANCHOR = 'docker-network-ports'
PREVIEWED_BY = 'docker-image-container'
OLD_PREVIEW_LINE = '다음 네트워크 수업 예고: nip.io의 여러 이름을 같은 루프백 IP에 연결하고 Nginx에서 요청을 나누는 흐름을 살펴볼 예정이에요.'
OLD_SCOPE = ('현재 Java·Git·터미널·화면 기초와 Docker·MySQL·PostgreSQL·H2·객체지향 원리 실습을 제공해요. '
             'Spring Boot·JPA·Spring Security는 후속 확장으로 계획하고 있어요. React·Tailwind는 기초만 다뤄요.')
NEW_SCOPE = OLD_SCOPE.replace('Docker·', 'Docker·nginx 웹서버·', 1)
SUMMARY = '웹서버 세 수업(파일 제공·리버스 프록시·이름별 분배)을 추가했어요.'
# The released player must grade Compose steps with exactly these sources (checks, mounts, cleanup).
GRADER_SOURCES = ('src/docker_lab.rs', 'src/docker_practice.rs')
spec = importlib.util.spec_from_file_location('web_content_publisher', ROOT / 'tools/publish-redesigned-courses.py')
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
        if ref['revision'] != key + '-1' or lesson['schema_version'] != 2:
            raise ValueError('Unexpected first revision or schema: ' + key)
        if not all(((t.get('git_terminal') or {}).get('docker') or {}).get('compose') for t in lesson['tasks']):
            raise ValueError('Every web-server step must be a graded Compose terminal step: ' + key)
        rows.append((ref, raw))
    if len({r['id'] for r, _ in rows}) != len(KEYS):
        raise ValueError('Duplicate web-server lesson identities')
    preview = course['lesson_previews'][next(r['id'] for r in course['lessons'] if r['repository'] == PREFIX + PREVIEWED_BY)]
    return course, rows, preview['scenario'][-1]


def merge_course(remote, local, new_preview_line):
    if remote.get('repository') != COURSE or remote.get('id') != local['id']:
        raise ValueError('Unexpected course identity')
    value = copy.deepcopy(remote)
    new = [next(r for r in local['lessons'] if r['repository'] == PREFIX + k) for k in KEYS]
    by_repo = {r['repository']: r for r in new}
    if len({r['repository'] for r in remote['lessons']}) != len(remote['lessons']):
        raise ValueError('Duplicate live repositories')
    for ref in remote['lessons']:
        if ref['repository'] in by_repo and ref != by_repo[ref['repository']]:
            raise ValueError('Concurrent web-server reference differs: ' + ref['repository'])
    existing = copy.deepcopy([r for r in remote['lessons'] if r['repository'] not in by_repo])
    if {r['id'] for r in existing} & {r['id'] for r in new}:
        raise ValueError('Web-server lesson ID collides with a live lesson')
    at = next(i for i, r in enumerate(existing) if r['repository'] == PREFIX + ANCHOR) + 1
    value['lessons'] = existing[:at] + copy.deepcopy(new) + existing[at:]
    ids = {r['id'] for r in value['lessons']}
    if any(p not in ids for r in new for p in r.get('prerequisites', [])):
        raise ValueError('Live course lacks a required web-server prerequisite')
    position = {r['id']: i for i, r in enumerate(value['lessons'])}
    if any(position[p] > position[r['id']] for r in new for p in r.get('prerequisites', [])):
        raise ValueError('A web-server prerequisite comes after the lesson in the live order')
    categories = value.setdefault('categories', [])
    for ref in new:
        if ref.get('category') and not any(c['id'] == ref['category'] for c in categories):
            raise ValueError('Live course lacks the web-server category: ' + ref['category'])
    previews = value.setdefault('lesson_previews', {})
    for ref in new:
        preview = local['lesson_previews'][ref['id']]
        if ref['id'] in previews and previews[ref['id']] != preview:
            raise ValueError('Concurrent web-server preview differs')
        previews[ref['id']] = copy.deepcopy(preview)
    lead = next(r['id'] for r in value['lessons'] if r['repository'] == PREFIX + PREVIEWED_BY)
    scenario = previews[lead]['scenario']
    if scenario[-1] not in (OLD_PREVIEW_LINE, new_preview_line):
        raise ValueError('Live lesson 36 preview changed since it was read; review it before publishing')
    scenario[-1] = new_preview_line
    if value.get('scope_note') not in (OLD_SCOPE, NEW_SCOPE):
        raise ValueError('Live scope note changed since it was read; review it before publishing')
    value['scope_note'] = NEW_SCOPE
    history = value.setdefault('change_history', [])
    if not any(h.get('summary') == SUMMARY for h in history):
        entry = next(h for h in json.loads((ROOT / 'tools/redesigned_courses/release.json').read_text(encoding='utf-8'))['course_changes']['java']
                     if h['summary'] == SUMMARY)
        history.insert(0, dict(entry, at=datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')))
    return value


def require_player_release(tag, commit):
    release = gh(f'repos/{SOURCE_REPO}/releases/tags/{tag}')
    if release.get('draft') or release.get('prerelease'):
        raise ValueError('Player release is not public/stable')
    required = {'molip-quest-3-windows-x64-setup.exe', 'molip-quest-3-macos-arm64.dmg', 'SHA256SUMS'}
    if not required.issubset({a['name'] for a in release['assets'] if a['size'] > 0}):
        raise ValueError('Player release lacks verified installer assets')
    obj = gh(f'repos/{SOURCE_REPO}/git/ref/tags/{tag}')['object']
    while obj['type'] == 'tag':
        obj = gh(f'repos/{SOURCE_REPO}/git/tags/{obj["sha"]}')['object']
    if obj['type'] != 'commit' or obj['sha'] != commit:
        raise ValueError('Player tag does not match deployment source commit')
    for path in GRADER_SOURCES:
        code = gh(f'repos/{SOURCE_REPO}/contents/{path}?ref={commit}')
        # Compare with the committed bytes: a Windows checkout may hold CRLF copies of the same blob.
        committed = subprocess.run(['git', 'show', 'HEAD:' + path], cwd=ROOT, capture_output=True, check=True).stdout
        if subprocess.run(['git', 'diff', '--quiet', 'HEAD', '--', path], cwd=ROOT).returncode != 0:
            raise ValueError('Uncommitted change in the verified grader source: ' + path)
        if base64.b64decode(code['content']) != committed:
            raise ValueError('Released player Compose grader differs from the verified source: ' + path)
    return release['html_url']


def verify_lessons(rows):
    for ref, raw in rows:
        data = gh(f'repos/{ref["repository"]}/contents/lesson.json?ref={ref["revision"]}')
        if base64.b64decode(data['content']) != raw:
            raise ValueError('Immutable web-server lesson differs: ' + ref['repository'])
        print(f'VERIFIED {ref["repository"]}@{ref["revision"]} sha256 {hashlib.sha256(raw).hexdigest()}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('--publish', action='store_true')
    actions.add_argument('--verify-only', action='store_true')
    parser.add_argument('--player-release')
    parser.add_argument('--source-commit')
    args = parser.parse_args()
    for key in KEYS:
        subprocess.run([sys.executable, str(ROOT / 'tools/build-redesigned-git.py'), '--check', '--lesson', key], cwd=ROOT / 'tools', check=True)
    subprocess.run([sys.executable, str(ROOT / 'tools/build-redesigned-course-bundle.py'), '--check'], cwd=ROOT, check=True)
    local, rows, preview_line = prepared()
    endpoint = f'repos/{COURSE}/contents/course.json'
    current = gh(endpoint + '?ref=main')
    remote = json.loads(base64.b64decode(current['content']))
    plan = merge_course(remote, local, preview_line)
    added = [r['repository'] for r in plan['lessons'] if r['repository'] not in {x['repository'] for x in remote['lessons']}]
    at = [r['repository'] for r in plan['lessons']].index(PREFIX + KEYS[0])
    print(f'Prepared web-server lessons: {", ".join(r["repository"] + "@" + r["revision"] for r, _ in rows)}', flush=True)
    print(f'Live course {len(remote["lessons"])} -> {len(plan["lessons"])} lessons; new: {added}; '
          f'placed at {at + 1}..{at + len(KEYS)} after {plan["lessons"][at - 1]["repository"]}; other live references preserved', flush=True)
    for ref, _ in rows:
        state = gh(f'repos/{ref["repository"]}/git/ref/tags/{ref["revision"]}', optional=True)
        print(f'Immutable tag {ref["repository"]}@{ref["revision"]}: {"exists" if state else "not published yet"}', flush=True)
    if not args.publish and not args.verify_only:
        print('PLAN ONLY: nothing was written.', flush=True)
        return
    user = gh('user')
    if (user['login'], user['id']) != ('jhs512', 4741844):
        raise ValueError('Unexpected publication account')
    if not args.player_release or not args.source_commit:
        raise ValueError('Publishing/verification requires the public player release and its source commit')
    release_url = require_player_release(args.player_release, args.source_commit)
    if args.publish:
        for ref, raw in rows:
            publisher.publish_file(ref['repository'], 'lesson.json', raw, ref['revision'])
        verify_lessons(rows)
        for _ in range(3):
            current = gh(endpoint + '?ref=main')
            remote = json.loads(base64.b64decode(current['content']))
            merged = merge_course(remote, local, preview_line)
            if merged == remote:
                break
            payload = dict(message='Publish the verified web-server lessons (issue #29)', branch='main', sha=current['sha'],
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
            print('COMMITTED course ' + result['commit']['sha'], flush=True)
            break
        else:
            raise ValueError('Concurrent course changes prevented publication')
    verify_lessons(rows)
    actual = json.loads(base64.b64decode(gh(endpoint + '?ref=main')['content']))
    expected = {ref['repository']: ref for ref, _ in rows}
    if {r['repository']: r for r in actual['lessons'] if r['repository'] in expected} != expected:
        raise ValueError('Live course web-server references differ')
    order = [r['repository'] for r in actual['lessons']]
    start = order.index(PREFIX + ANCHOR) + 1
    if order[start:start + len(KEYS)] != [PREFIX + k for k in KEYS]:
        raise ValueError('Live course does not place the web-server lessons right after ' + ANCHOR)
    for ref, _ in rows:
        if actual['lesson_previews'].get(ref['id']) != local['lesson_previews'][ref['id']]:
            raise ValueError('Live web-server preview differs')
    lead = next(r['id'] for r in actual['lessons'] if r['repository'] == PREFIX + PREVIEWED_BY)
    if actual['lesson_previews'][lead]['scenario'][-1] != preview_line or actual['scope_note'] != NEW_SCOPE:
        raise ValueError('Live lesson 36 preview or scope note was not updated')
    print('VERIFIED ' + COURSE + f' ({len(actual["lessons"])} live lessons)', flush=True)
    print('VERIFIED player ' + release_url, flush=True)


if __name__ == '__main__':
    main()
