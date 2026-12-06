"""Turn the teacher_outputs of a passing validator run into specific recorded patterns (issue #30).

usage: python patterns_from_evidence.py <key> [--write]
Reads target/issue30/<key>.json, prints one proposed pattern per narration bash action, and with
--write saves them to tools/principles_lessons/recorded/<key>.json. Every pattern is checked against
the real output it came from. Dynamic parts (ports, project names, clock times, durations, image IDs)
are generalised so a new run still matches. Derived from .scratch/issue-29-web-server/.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DYNAMIC = [
    (r'127\\\.0\\\.0\\\.1:[0-9]+', r'127\\.0\\.0\\.1:[0-9]+'),
    (r'(?<![0-9])1(?:72|92)\\\.[0-9]+\\\.[0-9]+\\\.[0-9]+', r'[0-9.]+'),
    (r'mq3lab\\-[0-9a-f]+\\-[0-9a-f]+', r'mq3lab-[0-9a-f-]+'),
    (r'[0-9]{4}/[0-9]{2}/[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}', r'[0-9/: ]+'),
    (r'\\\[(?:[0-9]{2}:){2}[0-9]{2}\\\]', r'\\[[0-9:]+\\]'),
    (r'(?<![0-9])[0-9]+#[0-9]+', r'[0-9]+#[0-9]+'),
    # Keep the whole seconds the narration names ("time=2초", "first=는 0초대"); only the fraction varies.
    (r'time=([0-9]+)\\\.[0-9]+', r'time=\1\\.[0-9]+'),
    (r'(first|total)=([0-9]+)\\\.[0-9]+s', r'\1=\2\\.[0-9]+s'),
    (r'걸린 시간 [0-9]+\\\.[0-9]+초', r'걸린 시간 [0-9.]+초'),
    (r' [0-9]+ seconds?', r' [0-9]+ seconds?'),
]


def esc(text):
    return re.escape(text).replace(r'\ ', ' ').replace(r'\#', '#')


def generalise(escaped):
    for pattern, replacement in DYNAMIC:
        escaped = re.sub(pattern, replacement, escaped)
    return escaped


def propose(output, later_build=False):
    command = output.split('\n', 1)[0]
    lines = [l.rstrip() for l in output.split('\n')[1:]]
    body = [l for l in lines if l.strip()]
    if command.startswith('docker compose up -d --wait'):
        return r'(?s)web-1\s+Healthy'
    for verb, word in (('stop', 'Stopped'), ('start', 'Started')):
        if command.startswith(f'docker compose {verb} '):
            return rf'(?s){command.split()[-1]}-1\s+{word}'
    if command.endswith('nginx -s reload'):
        return r'(?s)signal process started'
    if command.endswith(' &'):
        return r'(?m)^\[1\] [0-9]+\s*$'
    if command.startswith('curl -sSi'):
        status = next((l.strip() for l in body if l.startswith('HTTP/1.1 ')), None)
        if ' 200 ' not in status:
            return '(?s)' + esc(status)
        # The PTY may glue the last header to the body: keep only the Korean body after it.
        last = re.sub(r'^[A-Za-z-]+: [ -~]*?(?=[^ -~])', '', body[-1].strip())
        return '(?s)' + esc(status) + '.*' + generalise(esc(last))
    exited = re.search(r'(\w+)-1 exited with code (\d+)', output)
    if exited:
        logs = [l.split(' | ', 1)[1].strip() for l in body if re.match(rf'\s*{exited.group(1)}-1\s+\|', l)]
        content = [l for l in logs if l]
        head = generalise(esc(content[-1])) + '.*' if content else ''
        return f'(?s){head}{exited.group(1)}-1 exited with code {exited.group(2)}'
    if command.startswith('docker compose ps'):
        return '(?m)' + '|'.join(rf'{n}-1 .*Exited \({c}\)' for n, c in re.findall(r'-(\w+)-1 .*Exited \((\d+)\)', output))
    if command.startswith('docker inspect'):
        return '(?m)^' + esc(body[-1].strip()) + r'\s*$'
    if command.startswith('docker history'):
        marks = []
        for l in body:
            found = re.search(r'(COPY (?:tools|report|resize)\.sh \S+|BusyBox [0-9.]+|ADD alpine-minirootfs)', l)
            if found:
                marks.append(esc(found.group(1)))
        return '(?s)' + '.*'.join(marks)
    if re.match(r'docker compose build', command):
        built = re.findall(r'Image \S+-(\w+) Built', output)
        cached = ''
        if later_build and re.search(r'2/3\] COPY tools\.sh /app/tools\.sh\s*#[0-9]+ CACHED', output):
            # A rebuild right after the other image: the shared tools.sh layer must come from the cache.
            cached = r'2/3\] COPY tools\.sh /app/tools\.sh\s*#[0-9]+ CACHED.*'
        # Docker Desktop's Compose prints 'Image <project>-report Built'; the Linux CI's prints ' report  Built'.
        # Two images may finish in either order (the Rust regex crate has no lookahead, so spell both orders).
        done = [rf'[ -]{b}\s+Built' for b in built]
        orders = ['.*'.join(done)] if len(done) < 2 else ['.*'.join(done), '.*'.join(reversed(done))]
        return '(?s)' + cached + ('(?:' + '|'.join(orders) + ')' if len(orders) > 1 else orders[0])
    if ' logs ' in command or command.startswith('docker compose logs'):
        access = [l for l in body if 'status=' in l]
        if access:
            return '(?m)' + generalise(esc(access[-1].split(' | ', 1)[-1].strip())) + r'\s*$'
    if not body:
        return None
    pick = body[-2:] if len(body) >= 2 and len(body[-1]) < 6 else body[-1:]
    return '(?m)' + r'\s*\n'.join('^' + generalise(esc(l.strip())) + r'\s*$' for l in pick)


def rename(pattern):
    # The app reply became '응답한 앱: <app>' after this run ('app2이 답했어요' read wrong).
    return re.sub(r'\^(app[12])이 답했어요', r'^응답한 앱: \1', pattern)


def main():
    key = sys.argv[1]
    evidence = json.loads((ROOT / f'target/issue30/{key}.json').read_text(encoding='utf-8'))
    if not evidence.get('passed'):
        raise SystemExit(f'{key}: evidence did not pass')
    recorded = []
    for index, step in enumerate(evidence['steps'], 1):
        patterns = []
        builds = 0
        for output in step['teacher_outputs']:
            pattern = propose(output, later_build=builds > 0) or r'(?s).*'
            builds += output.startswith('docker compose build')
            if not re.search(pattern, output):
                raise SystemExit(f'step {index}: {pattern!r} does not match {output!r}')
            patterns.append({'pattern': rename(pattern)})
            print(f'{index}. {output.split(chr(10), 1)[0][:70]}\n     -> {pattern}')
        recorded.append(patterns)
    if '--write' in sys.argv:
        path = ROOT / f'tools/principles_lessons/recorded/{key}.json'
        path.write_text(json.dumps(recorded, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
        print('wrote', path)


if __name__ == '__main__':
    main()
