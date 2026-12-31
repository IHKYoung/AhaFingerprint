"""Four additional cells. Alternate two language blocks, preserving the original panel."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import os
import random
import shutil
import subprocess
import uuid

import collect
from panel import SPEC, append

EXTRA = json.loads((collect.ROOT / 'bench/selection-v1.json').read_text(encoding='utf-8'))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--jobs', type=int, choices=[1, 2, 3], default=2)
    ap.add_argument('--models', nargs='+', default=SPEC['requested_codex_models'])
    opt = ap.parse_args()
    if len(set(opt.models)) != len(opt.models):
        ap.error('duplicate model')
    n = sum(len(b['ids'])*len(b['languages']) for b in EXTRA['blocks'])
    print('selection-v1', n*len(opt.models)*EXTRA['test_round'], 'requests', flush=True)
    if not opt.run:
        return
    exe = os.environ.get('CODEX_APP_RUNTIME_CLI_PATH') or shutil.which('codex')
    version = subprocess.check_output([exe, '--version'], text=True).strip().split()[-1]
    help_text = subprocess.check_output([exe, 'exec', '--help'], text=True)
    if not all(k in help_text for k in ('--web-search', '--ephemeral', '--ignore-user-config')):
        ap.error('please use a Codex CLI that supports the required flags')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-')+uuid.uuid4().hex[:8]
    folder = collect.ROOT/'local'/stamp
    folder.mkdir(parents=True, exist_ok=False)
    print(folder.name, flush=True)
    jobs = {i: [] for i in range(1, EXTRA['test_round']+1)}
    for i, model in enumerate(opt.models, 1):
        for b, block in enumerate(EXTRA['blocks']):
            run = stamp+f'-{i:02}-{b+1}'
            path = folder/(run+'.jsonl')
            append(path, dict(format='first-answer-v1', id=run, bank=EXTRA['bank'],
                model=model, provider='openai', client='codex-exec', version=version,
                effort=SPEC['codex_effort'], settings='ephemeral / read-only / default tier / temperature unknown',
                note=EXTRA['id'], variant=SPEC['variant'], repeats=EXTRA['test_round'], **block))
            for job in collect.plan(block['ids'], block['languages'], 'A', EXTRA['test_round'], run):
                jobs[job['round']].append((path, model, job))
    def fetch(task):
        path, model, job = task
        row = collect.sample(job, exe, model, SPEC['codex_effort'], ['--web-search', 'disabled'])
        return path, model, row
    rng = random.Random(stamp)
    done = 0
    with ThreadPoolExecutor(opt.jobs) as pool:
        for rnd, group in jobs.items():
            rng.shuffle(group)
            for path, model, row in pool.map(fetch, group):
                append(path, row)
                done += 1
                if done % 6 == 0 or row['status'] == 'error':
                    print(rnd, done, model, row['status'], flush=True)


if __name__ == '__main__':
    main()
