"""Repeat the memory and CPU judgments of docker-resource-limits outside the player (issue #30).

Runs the lesson's own job.sh and count.sh in the pinned busybox image with the same limits as the
lesson's start and solution files, several times each, with Docker's default swap and with swap
turned off (--memory-swap equal to --memory). Prints one JSON report. The lesson grades the job's
own verdict line ("작업 완료", "결과: 5초 안에 끝났어요"); this shows the verdicts do not flip.

  python .scratch/issue-30-infra-deep/repeats.py [--runs 10] > .scratch/issue-30-infra-deep/evidence/repeats.json
"""
import argparse
import json
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/principles_lessons'))
from d1_image_container import BUSYBOX  # noqa: E402
from d4_resource_limits import COUNT, JOB  # noqa: E402

MEMORY = [  # (label, --memory, CHUNK_MB, expected exit code)
    ('start 1·6: 16m, 64MB at once', '16m', '64', 137),
    ('solution 1·6: 256m, 64MB at once', '256m', '64', 0),
    ('alternative 1·6: 128m, 64MB at once', '128m', '64', 0),
    ('solution 2: 16m, 4MB chunks', '16m', '4', 0),
    ('alternative 2: 16m, 8MB chunks', '16m', '8', 0),
    ('reject 2: 16m, 32MB chunks', '16m', '32', 137),
]
CPU = [('start 3: cpus 0.05', '0.05', '결과: 5초를 넘겼어요'), ('solution 3: cpus 1', '1', '결과: 5초 안에 끝났어요'),
       ('alternative 3: cpus 2', '2', '결과: 5초 안에 끝났어요')]


def run(folder, args, script):
    started = time.monotonic()
    done = subprocess.run(['docker', 'run', '--rm', *args, '-v', f'{folder}:/lab:ro', BUSYBOX, 'sh', f'/lab/{script}'],
                          capture_output=True, text=True, encoding='utf-8')
    return done.returncode, done.stdout + done.stderr, round(time.monotonic() - started, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--runs', type=int, default=10)
    parser.add_argument('--cpu-start-runs', type=int, default=5)
    args = parser.parse_args()
    report = dict(host=platform.platform(), docker=subprocess.run(['docker', 'version', '--format', '{{.Server.Version}} {{.Server.Os}}/{{.Server.Arch}}'],
                                                               capture_output=True, text=True).stdout.strip(),
                  image=BUSYBOX, memory=[], cpu=[])
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / 'job.sh').write_text(JOB, encoding='utf-8', newline='\n')
        (Path(folder) / 'count.sh').write_text(COUNT, encoding='utf-8', newline='\n')
        for label, memory, chunk, expected in MEMORY:
            for swap in ('default swap', 'no swap'):
                extra = ['--memory', memory] + (['--memory-swap', memory] if swap == 'no swap' else [])
                codes = [run(folder, extra + ['-e', f'CHUNK_MB={chunk}'], 'job.sh')[0] for _ in range(args.runs)]
                report['memory'].append(dict(case=label, swap=swap, expected=expected, exit_codes=codes,
                                             stable=all(c == expected for c in codes)))
                print(label, swap, codes, file=sys.stderr, flush=True)
        for label, cpus, verdict in CPU:
            runs = args.cpu_start_runs if cpus == '0.05' else args.runs
            results = [run(folder, ['--cpus', cpus], 'count.sh') for _ in range(runs)]
            times = [next((l.split()[2] for l in out.splitlines() if l.startswith('걸린 시간')), None) for _, out, _ in results]
            report['cpu'].append(dict(case=label, expected=verdict, measured=times,
                                      stable=all(verdict in out for _, out, _ in results)))
            print(label, times, file=sys.stderr, flush=True)
    report['all_stable'] = all(r['stable'] for r in report['memory'] + report['cpu'])
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
