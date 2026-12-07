"""Split the Principles runtime lesson checks into CI shards that each finish well inside 60 minutes.

Why: one job validating every principle lesson with real engines passed 56-57 minutes and then
hit the 60-minute job limit (run 47725195965). The owner decided not to raise the limit, so the
lessons are spread over several matrix jobs instead.

Splitting rule (docs/ci-principles-shards.md):
- The lesson list is `NEW_ORDER + LATER_ORDER + WEB_ORDER` from make.py, so a lesson added there
  is planned automatically. Nothing else has to be edited.
- Each lesson has an estimated duration in ci_timings.json (measured seconds, 4 validators in
  parallel). A lesson with no measurement counts as DEFAULT_SECONDS.
- Shards are filled longest-first, each lesson into the currently lightest shard. The shard count
  starts at ceil(total / SHARD_BUDGET_SECONDS) and grows until every shard's sum is at most
  SHARD_BUDGET_SECONDS. With 4 validators per job that is about 20 minutes of lesson wall time,
  leaving room for setup, a cold cargo cache and slower runners.
- A single lesson estimated above MAX_LESSON_SECONDS fails the plan: it cannot fit any shard
  safely and must be split into smaller lessons.

Coverage: every shard records each lesson it ran in target/principles-ran-shard-<n>.tsv. The
`coverage` command compares the union of those files with the full lesson list and fails on a
missing, duplicated or unknown lesson.

Commands:
  python tools/principles_lessons/ci_shards.py plan          # print shards, write GitHub outputs
  python tools/principles_lessons/ci_shards.py run --shard N KEY ...
  python tools/principles_lessons/ci_shards.py coverage DIR  # DIR holds the shards' .tsv files
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
TIMINGS = HERE / 'ci_timings.json'
CASES = ROOT / 'tests' / 'lesson-cases'

WORKERS = 4
SHARD_BUDGET_SECONDS = 4800
DEFAULT_SECONDS = 600
MAX_LESSON_SECONDS = 2400


def lessons() -> list[str]:
    """Every lesson the Principles runtime CI validates, in catalog order."""
    sys.path.insert(0, str(HERE))
    from make import LATER_ORDER, NEW_ORDER, WEB_ORDER
    return list(NEW_ORDER) + list(LATER_ORDER) + list(WEB_ORDER)


def load_timings(path: Path = TIMINGS) -> dict[str, int]:
    data = json.loads(path.read_text(encoding='utf-8'))
    return {key: int(value) for key, value in data.items() if not key.startswith('_')}


def plan(keys: list[str], timings: dict[str, int], budget: int = SHARD_BUDGET_SECONDS,
         default: int = DEFAULT_SECONDS, max_lesson: int = MAX_LESSON_SECONDS) -> list[list[str]]:
    """Pack the lessons into the fewest shards whose estimated sums stay within the budget."""
    duplicates = sorted(key for key, count in Counter(keys).items() if count > 1)
    if duplicates:
        raise ValueError('Lessons listed more than once: ' + ', '.join(duplicates))
    if not keys:
        return []
    cost = {key: timings.get(key, default) for key in keys}
    too_long = sorted(key for key in keys if cost[key] > max_lesson)
    if too_long:
        raise ValueError(f'Lessons estimated above {max_lesson}s; split them: ' + ', '.join(too_long))
    ordered = sorted(keys, key=lambda key: (-cost[key], key))
    count = max(1, math.ceil(sum(cost.values()) / budget))
    while True:
        shards: list[list[str]] = [[] for _ in range(count)]
        loads = [0] * count
        for key in ordered:
            lightest = min(range(count), key=lambda index: (loads[index], index))
            shards[lightest].append(key)
            loads[lightest] += cost[key]
        if max(loads) <= budget:
            position = {key: index for index, key in enumerate(keys)}
            return [sorted(shard, key=position.__getitem__) for shard in shards]
        count += 1


def coverage_problems(expected: list[str], ran: list[str]) -> list[str]:
    """Differences between the full lesson list and the lessons the shards actually ran."""
    counts = Counter(ran)
    problems = [f'missing: {key}' for key in expected if counts[key] == 0]
    problems += [f'ran {counts[key]} times: {key}' for key in expected if counts[key] > 1]
    problems += [f'not in the lesson list: {key}' for key in sorted(set(ran) - set(expected))]
    return problems


def summary(lines: list[str]) -> None:
    target = os.environ.get('GITHUB_STEP_SUMMARY')
    if target:
        with open(target, 'a', encoding='utf-8') as handle:
            handle.write('\n'.join(lines) + '\n')


def command_plan(_: argparse.Namespace) -> int:
    keys = lessons()
    timings = load_timings()
    missing_cases = [key for key in keys if not (CASES / f'{key}.json').is_file()]
    if missing_cases:
        print('No lesson case file for: ' + ', '.join(missing_cases), file=sys.stderr)
        return 1
    shards = plan(keys, timings)
    problems = coverage_problems(keys, [key for shard in shards for key in shard])
    if problems:
        print('Shard plan does not cover the lessons exactly once: ' + '; '.join(problems), file=sys.stderr)
        return 1
    stale = sorted(set(timings) - set(keys))
    if stale:
        print('Timings for lessons not in the list (ignored): ' + ', '.join(stale))
    lines = [f'### Principles runtime shard plan: {len(keys)} lessons, {len(shards)} shards',
             '', '| shard | lessons | estimated lesson-seconds | lessons |', '|---|---|---|---|']
    include = []
    for index, shard in enumerate(shards, 1):
        estimate = sum(timings.get(key, DEFAULT_SECONDS) for key in shard)
        unmeasured = [key for key in shard if key not in timings]
        print(f'shard {index}/{len(shards)}: {len(shard)} lessons, ~{estimate}s'
              + (f' (unmeasured, {DEFAULT_SECONDS}s each: {" ".join(unmeasured)})' if unmeasured else ''))
        print('  ' + ' '.join(shard))
        lines.append(f'| {index} | {len(shard)} | {estimate} | {" ".join(shard)} |')
        include.append({'shard': index, 'total': len(shards), 'lessons': ' '.join(shard)})
    print(f'total: {len(keys)} lessons = ' + ' + '.join(str(len(shard)) for shard in shards))
    summary(lines)
    output = os.environ.get('GITHUB_OUTPUT')
    if output:
        with open(output, 'a', encoding='utf-8') as handle:
            handle.write('matrix=' + json.dumps({'include': include}) + '\n')
    return 0


def command_run(args: argparse.Namespace) -> int:
    validator = ROOT / 'target' / 'debug' / 'examples' / 'validate_redesigned_lesson'
    record = ROOT / 'target' / f'principles-ran-shard-{args.shard}.tsv'
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text('', encoding='utf-8')

    def validate(key: str) -> tuple[int, int]:
        print(f'BEGIN {key}', flush=True)
        started = time.monotonic()
        result = subprocess.run([str(validator), f'tests/lesson-cases/{key}.json',
                                 f'target/principles-{key}.json'], cwd=ROOT)
        return result.returncode, round(time.monotonic() - started)

    failures = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as pool:
        pending = {pool.submit(validate, key): key for key in args.keys}
        for future in concurrent.futures.as_completed(pending):
            key = pending[future]
            try:
                code, seconds = future.result()
            except Exception as error:  # the validator could not start
                print(f'LAUNCH ERROR {key}: {error}', flush=True)
                code, seconds = 1, 0
            print(f'{"PASS" if code == 0 else "FAIL"} {key} ({seconds}s)', flush=True)
            # Written as each lesson ends, so a cancelled shard still shows what it covered.
            with open(record, 'a', encoding='utf-8') as handle:
                handle.write(f'{key}\t{seconds}\t{code}\n')
            if code:
                failures.append(key)
    if failures:
        print('Failed lessons: ' + ', '.join(failures), file=sys.stderr)
        return 1
    return 0


def command_coverage(args: argparse.Namespace) -> int:
    keys = lessons()
    ran, seconds, per_shard = [], {}, {}
    for path in sorted(Path(args.directory).rglob('principles-ran-shard-*.tsv')):
        rows = [line.split('\t') for line in path.read_text(encoding='utf-8').splitlines() if line]
        per_shard[path.stem.removeprefix('principles-ran-')] = len(rows)
        for key, took, _code in rows:
            ran.append(key)
            seconds[key] = int(took)
    print('lessons per shard: ' + ', '.join(f'{name}={count}' for name, count in sorted(per_shard.items())))
    print(f'expected {len(keys)}, ran {len(ran)} (sum of shards), distinct {len(set(ran))}')
    print('measured seconds (for ci_timings.json): ' + json.dumps(dict(sorted(seconds.items()))))
    problems = coverage_problems(keys, ran)
    summary([f'### Principles runtime coverage: {len(keys)} lessons expected, {len(ran)} ran in '
             f'{len(per_shard)} shards, ' + ('OK' if not problems else 'PROBLEMS: ' + '; '.join(problems))])
    if problems:
        print('Coverage problems: ' + '; '.join(problems), file=sys.stderr)
        return 1
    print('Every lesson ran exactly once.')
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('plan').set_defaults(handler=command_plan)
    run = commands.add_parser('run')
    run.add_argument('--shard', required=True)
    run.add_argument('keys', nargs='+')
    run.set_defaults(handler=command_run)
    cover = commands.add_parser('coverage')
    cover.add_argument('directory')
    cover.set_defaults(handler=command_coverage)
    args = parser.parse_args()
    return args.handler(args)


if __name__ == '__main__':
    raise SystemExit(main())
