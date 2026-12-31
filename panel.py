"""Sample a fixed multi-model panel. Use --run explicitly to send any requests."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import uuid

import collect

SPEC = json.loads((collect.ROOT / 'bench/core-v1.json').read_text(encoding='utf-8'))


def append(path, entry):
    with path.open('a', encoding='utf-8') as out:
        out.write(json.dumps(entry, ensure_ascii=False, separators=(',', ':'))+'\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--models', nargs='+', default=SPEC['requested_codex_models'])
    ap.add_argument('--jobs', type=int, default=3, choices=(1, 2, 3, 4))
    ap.add_argument('--run', action='store_true')
    opts = ap.parse_args()
    models = opts.models
    if len(models) != len(set(models)):
        ap.error('duplicate model')
    size = len(SPEC['ids'])*len(SPEC['languages'])
    total = size * SPEC['test_round'] * len(models)
    print(f"core-v1 · {len(models)} × {size} × {SPEC['test_round']} = {total} requests", flush=True)
    if not opts.run:
        return
    exe = os.environ.get('CODEX_APP_RUNTIME_CLI_PATH') or shutil.which('codex')
    if not exe:
        ap.error('Codex CLI not installed')
    version = subprocess.check_output([exe, '--version'], text=True).strip().split()[-1]
    help_text = subprocess.check_output([exe, 'exec', '--help'], text=True)
    if not all(flag in help_text for flag in ('--ephemeral','--ignore-user-config')):
        ap.error('Codex CLI does not support the isolation options')
    search = (['--web-search', 'disabled'] if '--web-search' in help_text
              else ['-c','web_search="disabled"'])
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-')+uuid.uuid4().hex[:8]
    folder = collect.ROOT/'local'/stamp
    folder.mkdir(parents=True, exist_ok=False)
    print(folder.name, flush=True)
    paths, plans, failures = {}, {}, {}
    for i, model in enumerate(models, 1):
        run = stamp+f'-{i:02}'
        paths[model] = folder/(run+'.jsonl')
        failures[model] = 0
        append(paths[model], dict(format='first-answer-v1', id=run, bank=SPEC['bank'],
            model=model, provider='openai', client='codex-exec', version=version,
            effort=SPEC['codex_effort'], settings='ephemeral / read-only / default tier / temperature unknown',
            note=SPEC['id'], variant=SPEC['variant'], ids=SPEC['ids'],
            languages=SPEC['languages'], repeats=SPEC['test_round']))
        plans[model] = list(collect.plan(SPEC['ids'], SPEC['languages'], SPEC['variant'],
                                         SPEC['test_round'], run))
    def fetch(model):
        return collect.sample(plans[model][index], exe, model, SPEC['codex_effort'], search)
    rng = random.Random(stamp)
    done = 0
    with ThreadPoolExecutor(max_workers=opts.jobs) as pool:
        for index in range(size * SPEC['test_round']):
            order = [m for m in models if failures[m] < 2]
            if not order:
                break
            rng.shuffle(order)
            for model, row in zip(order, pool.map(fetch, order)):
                append(paths[model], row)
                done += 1
                failures[model] = failures[model]+1 if row['status']=='error' else 0
                if index == 0 or row['status'] != 'pending' or done % 12 == 0:
                    print(done, model, row['status'], flush=True)
    print('Finished', done, 'of', total, flush=True)


if __name__ == '__main__':
    main()
