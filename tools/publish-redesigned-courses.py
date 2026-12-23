"""Publish the prepared independent repositories, without overwriting old courses.

Default is a local plan. --publish creates public repositories in the authorized
account, verifies every immutable lesson tag, then publishes course composition.
Re-running accepts identical files only. A conflicting file or tag stops the run.
"""
import argparse
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MARKER = 'Molip Quest 3: redesigned independent learning content'
module = importlib.util.spec_from_file_location('mq3_publisher', ROOT / 'tools/publish-principles-course.py')
publisher = importlib.util.module_from_spec(module)
module.loader.exec_module(publisher)
gh = publisher.gh
support_spec = importlib.util.spec_from_file_location('library_set_support', ROOT / 'tools/library_sets/support.py')
library_sets = importlib.util.module_from_spec(support_spec)
support_spec.loader.exec_module(library_sets)


def live_preflight(course, files):
    """Require the released binary's exact bundled lessons before changing any public pin."""
    old = (ROOT / 'tools/backend_advanced/build222.json').read_bytes()
    previous = json.loads(old)
    if previous['repository'] != course['repository'] or previous['id'] != course['id'] or len(files) != 6:
        raise ValueError('Unexpected live course')
    latest = gh('repos/jhs512/immersion-quest-3/releases/latest')
    tag = latest['tag_name']
    assets = [a['name'] for a in latest['assets']]
    if not all(any(a.endswith(ext) for a in assets) for ext in ('.exe','.dmg')):
        raise ValueError('Wait for both installers')
    pins = {course['repository']: hashlib.sha256(old).hexdigest()}
    for record, (repo, name, raw, revision) in zip(previous['lessons'], files, strict=True):
        key = repo.removeprefix('jhs512/mq3-lesson-redesigned-')
        if (record['repository'] != repo or record['revision'] != key+'-4' or revision != key+('-4' if key in ('kubernetes-lab','order-payout') else '-5')
                or record['id'] != json.loads(raw)['id']):
            raise ValueError('Unexpected revision: ' + repo)
        bundled = gh(f'repos/jhs512/immersion-quest-3/contents/courses/redesigned/{key}.json?ref={tag}')
        if base64.b64decode(bundled['content']) != raw:
            raise ValueError(f'{tag} does not bundle {key}')
        pins[repo] = record['sha256']
        prior = gh(f'repos/{repo}/contents/{name}?ref={key}-4')
        if hashlib.sha256(base64.b64decode(prior['content'])).hexdigest() != pins[repo]:
            raise ValueError('Previous tag changed: '+repo)
        if gh(f'repos/{repo}/git/ref/tags/{revision}', optional=True):
            if base64.b64decode(gh(f'repos/{repo}/contents/{name}?ref={revision}')['content']) != raw:
                raise ValueError('Immutable tag conflict: '+repo)
    for repo,name,raw in [(r,n,b) for r,n,b,_ in files]+[(course['repository'],'course.json',
            (ROOT / 'courses/redesigned-courses/backend-advanced.json').read_bytes())]:
        current = base64.b64decode(gh(f'repos/{repo}/contents/{name}')['content'])
        if current != raw and hashlib.sha256(current).hexdigest() != pins[repo]:
            raise ValueError('Unknown published revision: '+repo)
    return pins


def publish_file(repository, filename, raw, revision=None, pins=None):
    if not repository.startswith(('jhs512/mq3-lesson-redesigned-', 'jhs512/mq3-course-redesigned-')):
        raise ValueError('Publication is restricted to the new independent repositories')
    # Older apps reject a whole course that names a library set they do not pin.
    library_sets.require_publishable(filename, raw, gh)
    metadata = gh('repos/' + repository, optional=True)
    if metadata is None:
        metadata = gh('user/repos', 'POST', dict(name=repository.split('/')[1],
            private=False, description=MARKER, auto_init=True, has_issues=True))
    if metadata['owner']['login'] != 'jhs512' or metadata['description'] != MARKER or metadata['private']:
        raise ValueError(f'Unexpected repository ownership or provenance: {repository}')
    branch = metadata['default_branch']
    if branch != 'main':
        raise ValueError(f'Expected main branch, found {branch}: {repository}')
    endpoint = f'repos/{repository}/contents/{filename}'
    existing = gh(endpoint, optional=True)
    if existing is not None:
        if base64.b64decode(existing['content']) != raw:
            if not pins or pins.get(repository) != hashlib.sha256(base64.b64decode(existing['content'])).hexdigest():
                raise ValueError(f'Refusing to overwrite different published content: {repository}/{filename}')
            library_sets.gated_put(gh, endpoint, 'PUT', dict(message='Publish local runtime labs', branch=branch,
                sha=existing['sha'], content=base64.b64encode(raw).decode('ascii')))
    else:
        library_sets.gated_put(gh, endpoint, 'PUT', dict(message='Publish redesigned learning content', branch=branch,
            content=base64.b64encode(raw).decode('ascii')))
    if revision is not None:
        tag = gh(f'repos/{repository}/git/ref/tags/{revision}', optional=True)
        if tag is None:
            head = gh(f'repos/{repository}/git/ref/heads/main')
            gh(f'repos/{repository}/git/refs', 'POST', dict(ref='refs/tags/' + revision, sha=head['object']['sha']))
        published = gh(endpoint + '?ref=' + revision)
    else:
        published = gh(endpoint + '?ref=main')
    if base64.b64decode(published['content']) != raw:
        raise ValueError(f'Published bytes differ: {repository}')
    print(f'VERIFIED {repository}' + (f' @ {revision}' if revision else ''), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish', action='store_true')
    parser.add_argument('--backend-advanced', action='store_true', help='Only the independent advanced backend course')
    args = parser.parse_args()
    subprocess.run([sys.executable, str(ROOT / 'tools/build-redesigned-course-bundle.py'), '--check'], cwd=ROOT, check=True)
    directory = ROOT / 'courses/redesigned-courses'
    if args.backend_advanced:
        subprocess.run([sys.executable, str(ROOT / 'tools/backend_advanced/build.py'), '--check'], check=True)
        subprocess.run([sys.executable, str(ROOT / 'tools/backend_advanced/order_payout_map.py'), '--check'], check=True)
        manifests = [json.loads((directory / 'backend-advanced.json').read_text(encoding='utf-8'))]
        paths = {ref['id']: ROOT / 'courses/redesigned' / (ref['repository'].removeprefix(
            'jhs512/mq3-lesson-redesigned-') + '.json') for ref in manifests[0]['lessons']}
    else:
        manifests = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(directory.glob('*.json'))
                     if p.name != 'backend-advanced.json']
        if len(manifests) != 3:
            raise ValueError('Exactly three original course manifests are required')
        catalog = json.loads((ROOT / 'tools/redesigned_courses/catalog.json').read_text(encoding='utf-8'))
        paths = {lesson['id']: ROOT / 'courses/redesigned' / (lesson['key'] + '.json')
                 for course in catalog['courses'] for lesson in course['lessons']}
    files = []
    for course in manifests:
        for lesson in course['lessons']:
            raw = paths[lesson['id']].read_bytes()
            if hashlib.sha256(raw).hexdigest() != lesson['sha256']:
                raise ValueError('Lesson bytes do not match the prepared course')
            files.append((lesson['repository'], 'lesson.json', raw, lesson['revision']))
    if not args.publish:
        print(f'Prepared {len(files)} independent lessons and {len(manifests)} courses; no remote changes')
        return
    user = gh('user')
    if user['login'] != 'jhs512' or user['id'] != 4741844:
        raise ValueError('Unexpected gh account')
    pins = live_preflight(manifests[0], files) if args.backend_advanced else None
    for item in files:
        publish_file(*item, pins=pins)
    # A course is visible only after every referenced immutable lesson was verified.
    for course in manifests:
        name = course['repository'].removeprefix('jhs512/mq3-course-redesigned-')
        raw = (ROOT / 'courses/redesigned-courses' / (name + '.json')).read_bytes()
        publish_file(course['repository'], 'course.json', raw, pins=pins)


if __name__ == '__main__':
    main()
