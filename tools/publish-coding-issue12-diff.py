"""Show exactly what `publish-coding-issue12.py <course> --publish` would change in the public course.json.

Builds the merged course.json the publish run would write (same prepare + merge, no writes) and compares it
with the live remote: every lesson row, every row outside the listed lessons byte for byte (key order
included), lesson order, previews, course fields and change history. Exits non-zero on any difference
beyond the listed rows' revision/sha256/challenge_task and one new change-history entry.
    python tools/publish-coding-issue12-diff.py engineer-practical
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('issue12', ROOT / 'tools/publish-coding-issue12.py')
issue12 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(issue12)
remaining = issue12.remaining

name = sys.argv[1]
repository, remote, rows = remaining.prepare(name)
merged = remaining.merge(name, remote, rows, at='2000-01-01T00:00:00Z')
dump = lambda value: json.dumps(value, ensure_ascii=False, indent=2)
listed = {new['repository'] for _, new, _, _ in rows}
problems = []
if [r['repository'] for r in merged['lessons']] != [r['repository'] for r in remote['lessons']]:
    problems.append('lesson order changed')
untouched = 0
for before, after in zip(remote['lessons'], merged['lessons']):
    if before['repository'] in listed:
        changed = {k for k in set(before) | set(after) if before.get(k) != after.get(k)}
        if not changed <= set(remaining.UPDATED) or list(before) != list(after):
            problems.append(f'{before["repository"]}: unexpected fields {sorted(changed)}')
        print(f'ROW {before["repository"].removeprefix(remaining.PREFIX)}: '
              + ', '.join(f'{k} {before.get(k)} -> {after.get(k)}' for k in sorted(changed)))
    else:
        untouched += 1
        if dump(before) != dump(after):
            problems.append(f'{before["repository"]}: untouched row differs')
outside = {remaining.PREFIX + k for k in remaining.REMOTE_ONLY.get(name, ())}
print(f'untouched rows byte-identical: {untouched} (of which REMOTE_ONLY: {len(outside)})')
for field in sorted(set(remote) | set(merged)):
    if field in ('lessons', 'change_history'):
        continue
    if dump(remote.get(field)) != dump(merged.get(field)):
        problems.append(f'course field {field} differs')
history_before, history_after = remote.get('change_history', []), merged.get('change_history', [])
if history_after[1:] != history_before or len(history_after) != len(history_before) + 1:
    problems.append('change history differs beyond one new first entry')
else:
    print('change history: +1 entry:', dump(history_after[0]))
print('RESULT', 'OK' if not problems else 'DIFFERENCES: ' + '; '.join(problems))
sys.exit(1 if problems else 0)
