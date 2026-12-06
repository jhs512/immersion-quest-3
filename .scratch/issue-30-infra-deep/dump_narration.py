"""Print each step's narration with the real teacher output of every typed command (for review)."""
import json, sys
key = sys.argv[1]
c = json.load(open(f'courses/redesigned/{key}.json', encoding='utf-8'))
ev = json.load(open(f'target/issue30/{key}.json', encoding='utf-8'))
for i, (t, e) in enumerate(zip(c['tasks'][-len(ev['steps']):], ev['steps']), 1):
    outs = iter(e['teacher_outputs'])
    print(f'## {i} {t["title"]}')
    for a in t['narration']:
        if a['action'] == 'bash_command':
            o = next(outs, '?').split('\n')
            print('  $', a['command'][:70], '  #', a.get('say', ''))
            body = [x.strip() for x in o[1:] if x.strip() and 'Network ' not in x and 'Creating' not in x and 'Created' not in x]
            for x in body[-6:]: print('      |', x[:170])
        elif a['action'] == 'say':
            print('   >', a['text'])
        elif a['action'] == 'patch_code':
            print('   ~ patch', a.get('file'), ':', a['before'][:50].replace('\n','⏎'), '→', a['after'][:60].replace('\n','⏎'))
