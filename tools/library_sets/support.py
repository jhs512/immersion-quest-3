"""Which library sets an app build can run, and whether a public release supports a course.

A lesson names library sets (`"libraries": ["spring-boot-web"]`). An app that does not know a
name rejects the whole course update and keeps the installed course, so a course must not be
published before a public app release that pins every set its lessons name.

    python tools/library_sets/support.py            # names this checkout pins
    python tools/library_sets/support.py --notes    # the line for the release notes
"""
import argparse, base64, json, pathlib, re, subprocess

ROOT=pathlib.Path(__file__).resolve().parents[2]
APP='jhs512/immersion-quest-3'
SOURCE='src/library_sets.rs'
ARM=re.compile(r'"([a-z0-9][a-z0-9-]*)"=>Some\(')


def names_in(source):
    """Set names from the `set()` match arms of src/library_sets.rs."""
    return sorted(set(ARM.findall(source)))


def local_names():
    return names_in((ROOT/SOURCE).read_text(encoding='utf-8'))


def lesson_sets(lessons):
    """Every set any task of the given lesson documents names."""
    return sorted({name for lesson in lessons for task in lesson.get('tasks',[]) for name in task.get('libraries',[])})


def gh(path):
    return json.loads(subprocess.check_output(['gh','api',path],text=True,encoding='utf-8'))


def release_names(tag,api=gh):
    file=api(f'repos/{APP}/contents/{SOURCE}?ref={tag}')
    return names_in(base64.b64decode(file['content']).decode('utf-8'))


def require_release_supports(tag,names,api=gh):
    """Raise unless `tag` is a public, stable release with both installers that pins `names`."""
    release=api(f'repos/{APP}/releases/tags/{tag}')
    if release.get('draft') or release.get('prerelease'):
        raise ValueError(f'{tag} is not a public stable release')
    assets=[asset['name'].lower() for asset in release.get('assets',[])]
    if not any(name.endswith('.exe') for name in assets) or not any(name.endswith('.dmg') for name in assets):
        raise ValueError(f'{tag} lacks the Windows or macOS installer')
    missing=sorted(set(names)-set(release_names(tag,api)))
    if missing:
        raise ValueError(f'{tag} does not support library sets: {", ".join(missing)}')


def require_latest_release_supports(names,api=gh):
    """Raise unless the latest public release pins `names`; return its tag (None for no sets)."""
    if not names:return None
    tag=api(f'repos/{APP}/releases/latest')['tag_name']
    require_release_supports(tag,names,api)
    return tag


# Lesson schema versions every public release since build 184 accepts. A newer version marks a new
# runtime (5: a web page with its own API origin) that older players reject.
SCHEMA_BASELINE=4
BASELINE_SINCE=184
SCHEMAS=re.compile(r'matches!\(self\.schema_version,([0-9|]+)\)')
SCHEMA_MAX=re.compile(r'pub const LESSON_SCHEMA_MAX: *u32 *= *([0-9]+);')
# A player with `Lesson::needs_newer_app` sets a lesson of an unknown schema aside and applies the
# rest of the course; an older player refuses the whole course for that one lesson.
SKIPS_NEWER=re.compile(r'fn needs_newer_app\(')
# The oldest app build learners may still run. Every public release from it on must open every
# course a publisher writes. Raise it only after deciding to stop supporting the builds below.
SUPPORTED=pathlib.Path(__file__).with_name('supported-apps.json')
BUILD=re.compile(r'-build\.([0-9]+)$')


def min_supported_build():
    return json.loads(SUPPORTED.read_text(encoding='utf-8'))['min_supported_build']


def release_schemas(tag,api=gh):
    """Lesson schema versions the player at `tag` accepts (src/repository_course.rs)."""
    return release_player(tag,api)['schemas']


_PLAYERS={}


def release_player(tag,api=gh):
    """What the player at `tag` opens: lesson schemas, whether it skips newer ones, and set names.
    A published tag never changes, so one run asks GitHub once per tag."""
    if (api,tag) not in _PLAYERS:_PLAYERS[api,tag]=read_player(tag,api)
    return _PLAYERS[api,tag]


def read_player(tag,api):
    text=base64.b64decode(api(f'repos/{APP}/contents/src/repository_course.rs?ref={tag}')['content']).decode('utf-8')
    found=SCHEMAS.search(text);top=SCHEMA_MAX.search(text)
    if found:schemas=sorted(int(v) for v in found.group(1).split('|'))
    elif top:schemas=list(range(1,int(top.group(1))+1))
    else:raise ValueError(f'{tag}: cannot read the accepted lesson schema versions')
    return {'schemas':schemas,'skips_newer':bool(SKIPS_NEWER.search(text)),'names':None}


def supported_releases(api=gh,minimum=None):
    """Tags of every public stable release with both installers, from the supported minimum build
    on, oldest first. The latest release is always among them."""
    minimum=min_supported_build() if minimum is None else minimum
    found=[]
    for page in range(1,51):
        rows=api(f'repos/{APP}/releases?per_page=100&page={page}')
        for release in rows:
            build=BUILD.search(release.get('tag_name',''))
            if not build or int(build.group(1))<minimum or release.get('draft') or release.get('prerelease'):continue
            assets=[asset['name'].lower() for asset in release.get('assets',[])]
            if any(name.endswith('.exe') for name in assets) and any(name.endswith('.dmg') for name in assets):
                found.append((int(build.group(1)),release['tag_name']))
        if len(rows)<100 or any((b:=BUILD.search(r.get('tag_name',''))) and int(b.group(1))<minimum for r in rows):break
    latest=api(f'repos/{APP}/releases/latest')['tag_name']
    tags=[tag for _,tag in sorted(found)]
    if latest not in tags:raise ValueError(f'the latest release {latest} is not in the supported range (build {minimum} and newer)')
    return tags


def lesson_problems(lesson,tags,api=gh):
    """Why some supported release cannot open this lesson. A release that skips lessons of a newer
    schema is fine with one (it shows "앱 업데이트 필요"), but the latest release must open it."""
    sets=lesson_sets([lesson]);schema=lesson.get('schema_version',1)
    problems=[]
    for tag in tags:
        player=release_player(tag,api)
        if sets:
            if player['names'] is None:player['names']=release_names(tag,api)
            missing=sorted(set(sets)-set(player['names']))
            if missing:problems.append(f'{tag} does not support library sets: {", ".join(missing)}')
        if schema not in player['schemas'] and not (player['skips_newer'] and schema>max(player['schemas']) and tag!=tags[-1]):
            problems.append(f'{tag} does not accept lesson schema {schema}')
    return problems


def pinned_lesson(reference,api=gh):
    """The lesson document a course pins, checked against its SHA-256 like the app does."""
    import hashlib
    data=api(f'repos/{reference["repository"]}/contents/lesson.json?ref={reference["revision"]}')
    if data.get('encoding')!='base64':raise ValueError(f'{reference["repository"]}@{reference["revision"]}: lesson.json is not readable as base64')
    raw=base64.b64decode(data['content'])
    if hashlib.sha256(raw).hexdigest()!=reference['sha256'].lower():
        raise ValueError(f'{reference["repository"]}@{reference["revision"]}: lesson.json differs from the pinned sha256')
    return json.loads(raw)


def require_publishable(filename,raw,api=gh,lessons=None):
    """Gate for every publisher, run before a lesson.json or course.json is written.

    A course is one unit for the app: an app that cannot open one lesson refuses the whole course
    (players without `needs_newer_app`) or hides that lesson. So a course.json is checked with every lesson it
    pins, and a lesson.json on its own, against every public release from `min_supported_build`
    (supported-apps.json) to the latest, not only the latest. `lessons` maps lesson ids to
    documents already in hand; the rest are read at their pinned revisions. Returns the checked
    tags (None when nothing needed checking)."""
    if filename not in ('lesson.json','course.json'):return None
    document=json.loads(raw)
    if filename=='lesson.json':documents=[document]
    else:
        lessons=lessons or {}
        documents=[json.loads(lessons[ref['id']]) if ref['id'] in lessons else pinned_lesson(ref,api) for ref in document['lessons']]
    if all(not lesson_sets([lesson]) and lesson.get('schema_version',1)<=SCHEMA_BASELINE for lesson in documents) and min_supported_build()>=BASELINE_SINCE:
        return None
    tags=supported_releases(api)
    problems=[]
    for lesson in documents:
        problems+=[f'{lesson.get("id","lesson")}: {problem}' for problem in lesson_problems(lesson,tags,api)]
    if problems:raise ValueError('not publishable to the supported apps:\n'+'\n'.join(problems))
    return tags


def gated_put(send,*args,**kwargs):
    """Write a repository file through the gate: `gated_put(gh, endpoint, 'PUT', body)` runs
    `require_publishable` on a lesson.json or course.json body, then calls `send(*args, **kwargs)`.
    Every publisher calls GitHub's contents PUT only like this (tools/test_library_set_support.py)."""
    api=kwargs.pop('gate_api',gh)
    endpoint=next(arg for arg in args if isinstance(arg,str))
    body=kwargs.get('body') or next((arg for arg in args if isinstance(arg,dict)),None)
    found=re.match(r'/?repos/[^/]+/[^/]+/contents/([^?]+)',endpoint)
    if not found or body is None or 'content' not in body:raise ValueError(f'gated_put needs a contents endpoint and body: {endpoint}')
    require_publishable(found.group(1).rsplit('/',1)[-1],base64.b64decode(body['content']),api)
    return send(*args,**kwargs)


def main():
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--notes',action='store_true')
    names=local_names()
    if parser.parse_args().notes:
        boot=re.search(r"^BOOT='([^']+)'",(ROOT/'tools/library_sets/resolve.py').read_text(encoding='utf-8'),re.M).group(1)
        print(f'Java library sets for lessons: {", ".join(names)} (Spring Boot {boot}, every jar pinned by SHA-256).')
    else:
        print('\n'.join(names))


if __name__=='__main__':main()
