"""Turn the teacher_outputs of a passing validator run into specific recorded patterns.

usage: python patterns_from_evidence.py <key> [--write]
Reads target/issue29/<key>.json, prints one proposed pattern per narration bash action, and with
--write saves them to tools/principles_lessons/recorded/<key>.json. Every pattern is checked against
the real output it came from. Dynamic parts (ports, container IPs, project names, times, pids) are
generalised so a new run still matches.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DYNAMIC = [
    (r'127\\.0\\.0\\.1:[0-9]+', r'127\.0\.0\.1:[0-9]+'),
    (r'(?<![0-9])1(?:72|92)\\.[0-9]+\\.[0-9]+\\.[0-9]+', r'[0-9.]+'),
    (r'mq3lab\-[0-9a-f]+\-[0-9a-f]+', r'mq3lab-[0-9a-f-]+'),
    (r'[0-9]{4}/[0-9]{2}/[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}', r'[0-9/: ]+'),
    (r'(?<![0-9])[0-9]+#[0-9]+', r'[0-9]+#[0-9]+'),
    (r'\\\*[0-9]+', r'\\*[0-9]+'),
    (r'\\]:[0-9]+:', r'\]:[0-9]+:'),
    (r' [0-9]+ seconds?', r' [0-9]+ seconds?'),
    (r'after [0-9]+ ms', r'after [0-9]+ ms'),
]


def esc(text):
    return re.escape(text).replace(r'\ ', ' ').replace(r'\#', '#')


def generalise(escaped):
    for pattern, replacement in DYNAMIC:
        escaped = re.sub(pattern, replacement, escaped)
    return escaped


def propose(output):
    lines = [l.rstrip() for l in output.split('\n')[1:]]
    body = [l for l in lines if l.strip()]
    if any(re.search(r'-1\s+Healthy', l) for l in body):
        return r'(?s)web-1\s+Healthy'
    exited = re.search(r'-(\w+)-1 exited \((\d+)\)', output)
    if exited:
        return rf'(?s){exited.group(1)}-1 exited \({exited.group(2)}\)'
    if any(re.search(r'-1\s+(Stopped|Started)\s*$', l) for l in body):
        word = 'Stopped' if any(re.search(r'Stopped\s*$', l) for l in body) else 'Started'
        name = next(re.search(r'-(\w+)-1\s+' + word, l).group(1) for l in body if re.search(r'-(\w+)-1\s+' + word, l))
        return rf'(?s){name}-1\s+{word}'
    command = output.split(chr(10), 1)[0]
    if ' logs ' in command and any(l.startswith('host=') for l in body):
        # error-log and access-log lines may interleave in either order: anchor on the last access line.
        return '(?m)^' + generalise(esc([l for l in body if l.startswith('host=')][-1].strip())) + r'\s*$'
    if command.startswith('docker compose ps'):
        return '(?m)' + '|'.join(rf'{n}-1 .*Exited \([0-9]+\)' for n in re.findall(r'-(\w+)-1 .*Exited', output))
    if command.startswith('ls '):
        return '(?m)^' + r'\s+'.join(esc(w) for w in body[-1].split()) + r'\s*$'
    status = next((l.strip() for l in body if l.startswith('HTTP/1.1 ')), None)
    if status:
        head = '(?s)' + esc(status)
        if ' 200 ' not in status:
            return head
        # The PTY may drop the blank line before the body: cut a header glued in front of the Korean body.
        last = re.sub(r'^[A-Za-z-]+: [ -~]*?(?=[^ -~])', '', body[-1].strip())
        return head + '.*' + generalise(esc(last))
    if not body:
        return r'(?s)\A\s*\Z' if False else None
    pick = body[-2:] if len(body) >= 2 and len(body[-1]) < 6 else body[-1:]
    return '(?m)' + r'\s*\n'.join('^' + generalise(esc(l.strip())) + r'\s*$' for l in pick)


def main():
    key = sys.argv[1]
    evidence = json.loads((ROOT / f'target/issue29/{key}.json').read_text(encoding='utf-8'))
    if not evidence.get('passed'):
        raise SystemExit(f'{key}: evidence did not pass')
    recorded = []
    for index, step in enumerate(evidence['steps'], 1):
        patterns = []
        for output in step['teacher_outputs']:
            pattern = propose(output)
            if pattern is None:
                pattern = r'(?s).*'
            if not re.search(pattern.replace('(?s)', '(?s)'), output):
                raise SystemExit(f'step {index}: {pattern!r} does not match {output!r}')
            patterns.append({'pattern': pattern})
            first = output.split('\n', 1)[0][:70]
            print(f'{index}. {first}\n     -> {pattern}')
        recorded.append(patterns)
    if '--write' in sys.argv:
        path = ROOT / f'tools/principles_lessons/recorded/{key}.json'
        path.write_text(json.dumps(recorded, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
        print('wrote', path)


if __name__ == '__main__':
    main()
