"""After a publish: re-fetch the public course.json and the given lesson tags, compare bytes with the reported
sha256 values and local files, diff course.json against its parent commit, and count interaction steps
across the whole public course.
    python postpublish_check.py <course> <course_sha256> <key>=<revision>=<sha256> ...
"""
import hashlib, json, subprocess, sys

course_name, course_sha, *pins = sys.argv[1:]
repo = f'jhs512/mq3-course-redesigned-{course_name}'


def raw(repository, path, ref=None):
    url = f'repos/{repository}/contents/{path}' + (f'?ref={ref}' if ref else '')
    return subprocess.run(['gh', 'api', url, '-H', 'Accept: application/vnd.github.raw'], capture_output=True, check=True).stdout


def gh(path, jq):
    return subprocess.run(['gh', 'api', path, '--jq', jq], capture_output=True, text=True, check=True).stdout.strip()


ok = True
head = gh(f'repos/{repo}/commits/main', '.sha')
parent = gh(f'repos/{repo}/commits/{head}', '.parents[0].sha')
body = raw(repo, 'course.json')
print('course main', head, 'parent', parent)
print('course.json sha256', hashlib.sha256(body).hexdigest(), 'match', hashlib.sha256(body).hexdigest() == course_sha)
ok &= hashlib.sha256(body).hexdigest() == course_sha
course = json.loads(body)
before = json.loads(raw(repo, 'course.json', parent))
rows = {r['revision']: r for r in course['lessons']}
for pin in pins:
    key, revision, sha = pin.split('=')
    row = rows[revision]
    tagged = raw(row['repository'], 'lesson.json', revision)
    local = open(f'courses/redesigned/{key}.json', 'rb').read()
    checks = (hashlib.sha256(tagged).hexdigest() == sha, row['sha256'] == sha, hashlib.sha256(local).hexdigest() == sha)
    print(revision, 'tag', checks[0], 'pin', checks[1], 'local', checks[2])
    ok &= all(checks)
# Diff against the parent commit: only the listed rows, the change history and nothing else.
listed = {rows[p.split('=')[1]]['repository'] for p in pins}
dump = lambda v: json.dumps(v, ensure_ascii=False, sort_keys=False)
same_order = [r['repository'] for r in before['lessons']] == [r['repository'] for r in course['lessons']]
other = sum(1 for a, b in zip(before['lessons'], course['lessons']) if a['repository'] not in listed and dump(a) != dump(b))
fields = [k for k in set(before) | set(course) if k not in ('lessons', 'change_history', 'lesson_previews') and before.get(k) != course.get(k)]
previews = [k for k in before.get('lesson_previews', {}) if before['lesson_previews'][k] != course.get('lesson_previews', {}).get(k)]
history = len(course['change_history']) - len(before['change_history'])
print('order same', same_order, 'other rows changed', other, 'course fields changed', fields, 'previews changed', previews, 'history +', history)
ok &= same_order and not other and not fields and not previews and history == 1 and course['change_history'][1:] == before['change_history']
count = steps = 0
mismatch = []
per = {}
for row in course['lessons']:
    lesson_bytes = raw(row['repository'], 'lesson.json', row['revision'])
    if hashlib.sha256(lesson_bytes).hexdigest() != row['sha256']:
        mismatch.append(row['revision'])
    tasks = json.loads(lesson_bytes)['tasks']
    steps += len(tasks)
    hits = sum('interaction' in t for t in tasks)
    count += hits
    if hits:
        per[row['repository'].removeprefix('jhs512/mq3-lesson-redesigned-')] = hits
print(f'{course_name}: lessons {len(course["lessons"])} steps {steps} interaction {count} pin mismatch {mismatch}')
print('remaining interaction by lesson', per)
print('RESULT', 'OK' if ok and not mismatch else 'PROBLEM')
