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
SCHEMAS=re.compile(r'matches!\(self\.schema_version,([0-9|]+)\)')


def release_schemas(tag,api=gh):
    """Lesson schema versions the player at `tag` accepts (src/repository_course.rs)."""
    file=api(f'repos/{APP}/contents/src/repository_course.rs?ref={tag}')
    found=SCHEMAS.search(base64.b64decode(file['content']).decode('utf-8'))
    if not found:raise ValueError(f'{tag}: cannot read the accepted lesson schema versions')
    return sorted(int(v) for v in found.group(1).split('|'))


def require_publishable(filename,raw,api=gh):
    """Gate for the shared lesson publishers: a lesson.json naming library sets, or using a lesson
    schema newer than SCHEMA_BASELINE, is published only when the latest public app release pins
    every set and accepts that schema version."""
    if filename!='lesson.json':return None
    lesson=json.loads(raw)
    tag=require_latest_release_supports(lesson_sets([lesson]),api)
    schema=lesson.get('schema_version',1)
    if schema>SCHEMA_BASELINE:
        tag=tag or api(f'repos/{APP}/releases/latest')['tag_name']
        if schema not in release_schemas(tag,api):
            raise ValueError(f'{tag} does not accept lesson schema {schema}')
    return tag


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
