import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
for folder in sys.argv[1:]:
    c = json.loads((ROOT / f'tools/redesigned_lessons/{folder}/content.json').read_text(encoding='utf-8'))
    usage = {}
    for i, t in enumerate(c['tasks'], 1):
        for s in {(a.get('text') or a.get('say') or '').strip() for a in t['narration']}:
            if len(s) >= 12: usage.setdefault(s, []).append(i)
    for s, ids in usage.items():
        if len(ids) >= 3: print(folder, ids, s)
