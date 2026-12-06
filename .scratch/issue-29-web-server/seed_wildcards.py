"""Write recorded/<key>.json with one wildcard pattern per narration command (first capture pass only)."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
for key, folder in [a.split('=') for a in sys.argv[1:]]:
    content = json.loads((ROOT / f'tools/redesigned_lessons/{folder}/content.json').read_text(encoding='utf-8'))
    rec = [[{'pattern': '(?s).*'} for a in t['narration'] if a['action'] == 'bash_command'] for t in content['tasks']]
    (ROOT / f'tools/principles_lessons/recorded/{key}.json').write_text(json.dumps(rec, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(key, [len(r) for r in rec])
