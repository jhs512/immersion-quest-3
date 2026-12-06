"""Correct the step count in the engineer-practical batch-4 change-history summary (issue #12, 2026-12-06).

The batch-4 entry (course commit ffe236f1) says 75 problems; 28+23+9+15+5 = 80 were converted. This edits
only that summary string. The run stops unless the re-serialized remote is byte-identical to the remote
blob and the new file differs from it in exactly one line. The write is a compare-and-swap on the blob sha
and every byte is read back.

    python tools/publish-history-correction.py [--publish]
"""
import argparse
import base64
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
# Every contents write passes the publish gate first (tools/library_sets/support.py gated_put).
import importlib.util as _gate_util
_gate_spec = _gate_util.spec_from_file_location('library_set_support', __import__('pathlib').Path(__file__).resolve().parent / 'library_sets/support.py')
publish_gate = _gate_util.module_from_spec(_gate_spec)
_gate_spec.loader.exec_module(publish_gate)

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('trace_publisher', ROOT / 'tools/publish-coding-trace-reset.py')
trace = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trace)
gh = trace.gh

COURSE = 'engineer-practical'
PARENT = 'ffe236f108f4cddee47e11bd112a697fae78eb59'
OLD = '설계 패턴·서버 모듈·화면·보안·종합 5수업의 판단·용어 문제 75개를 코드를 고쳐 실행하는 문제로 바꿨어요.'
NEW = '설계 패턴·서버 모듈·화면·보안·종합 5수업의 판단·용어 문제 80개를 코드를 고쳐 실행하는 문제로 바꿨어요.'


def dump(course):
    return (json.dumps(course, ensure_ascii=False, indent=2) + '\n').encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    repository, file, remote = trace.read_course(COURSE)
    raw = base64.b64decode(file['content'])
    head = gh(f'repos/{repository}/commits/main')['sha']
    if head != PARENT:
        raise ValueError(f'course main moved: {head}')
    if dump(remote) != raw:
        raise ValueError('remote course.json does not re-serialize byte-identically')
    hits = [i for i, entry in enumerate(remote['change_history']) if entry.get('summary') == OLD]
    if hits != [0]:
        raise ValueError(f'expected the old summary only in the newest entry, found {hits}')
    remote['change_history'][0]['summary'] = NEW
    body = dump(remote)
    diff = [line for line in difflib.unified_diff(raw.decode().splitlines(), body.decode().splitlines(), lineterm='', n=0)
            if not line.startswith(('---', '+++', '@@'))]
    print('\n'.join(diff))
    if len(diff) != 2 or diff[0] != '-' + diff[0][1:] or OLD not in diff[0] or NEW not in diff[1] \
            or diff[0].replace(OLD, NEW)[1:] != diff[1][1:]:
        raise ValueError('difference is not exactly the one summary line')
    print(f'before sha256 {hashlib.sha256(raw).hexdigest()} bytes {len(raw)}')
    print(f'after  sha256 {hashlib.sha256(body).hexdigest()} bytes {len(body)}')
    print('DRY RUN OK: one line differs')
    if not args.publish:
        return
    user = gh('user')
    if (user['login'], user['id']) != ('jhs512', 4741844):
        raise ValueError('Unexpected GitHub account')
    result = publish_gate.gated_put(gh, f'repos/{repository}/contents/course.json', 'PUT', dict(
        message='Correct the batch-4 change-history count: 80 problems, not 75', branch='main',
        sha=file['sha'], content=base64.b64encode(body).decode('ascii')))
    commit = result['commit']['sha']
    readback = base64.b64decode(gh(f'repos/{repository}/contents/course.json?ref={commit}')['content'])
    if readback != body:
        raise ValueError('published course readback differs')
    main_back = base64.b64decode(gh(f'repos/{repository}/contents/course.json?ref=main')['content'])
    if main_back != body:
        raise ValueError('course.json@main differs from the published bytes')
    print(f'Course {COURSE} commit {commit} sha256 {hashlib.sha256(readback).hexdigest()} bytes {len(readback)}')


if __name__ == '__main__':
    main()
