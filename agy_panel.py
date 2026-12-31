"""Optional Antigravity CLI panel. Only model responses enter local staging."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import random
import shutil
import subprocess
import tempfile
import uuid

import collect
from panel import SPEC, append

LABELS = ['gemini-4-neon-low', 'claude-sonnet-5-5-low']


def sample(exe, model, question):
    row = dict(question, at=datetime.now(timezone.utc).isoformat(timespec='milliseconds'),
               raw='', first='', concept='', status='error')
    with tempfile.TemporaryDirectory(prefix='ahafp-agy-') as work:
        argv = [exe, '--no-server', '-p', question['prompt'], '--model', model,
                '--disable-slash-commands', '--sandbox', '--print-timeout', '70s',
                '--output-format', 'json']
        try:
            reply = subprocess.run(argv, cwd=work, input='', capture_output=True,
                                   encoding='utf-8', timeout=90)
            data = json.loads(reply.stdout)
        except (ValueError, OSError, subprocess.TimeoutExpired):
            return row
    if reply.returncode or data.get('status') != 'SUCCESS':
        return row
    if data.get('num_turns') != 1:
        return dict(row, status='invalid')
    text = data.get('response', '')
    return dict(row, raw=text, status='pending' if text.strip() else 'invalid')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--jobs', type=int, choices=(1, 2, 3, 4), default=2)
    parser.add_argument('--models', nargs='+', default=LABELS)
    args = parser.parse_args()
    if len(set(args.models)) != len(args.models):
        parser.error('duplicate model')
    n = len(SPEC['ids'])*len(SPEC['languages'])*SPEC['test_round']
    print('Antigravity', n*len(args.models), 'requests', flush=True)
    if not args.run:
        return
    exe = shutil.which('agy')
    if not exe or subprocess.run([exe,'login','--status'],capture_output=True).returncode:
        parser.error('Antigravity CLI login required')
    version = subprocess.check_output([exe, '--version'], text=True).strip()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-')+uuid.uuid4().hex[:8]
    folder = collect.ROOT/'local'/stamp
    folder.mkdir(parents=True, exist_ok=False)
    print(folder.name, flush=True)
    plans, paths, failures = {}, {}, {}
    for i, model in enumerate(args.models,1):
        run = stamp+f'-{i:02}'
        paths[model] = folder/(run+'.jsonl')
        failures[model] = 0
        suffix = model.rsplit('-', 1)[-1]
        effort = suffix if suffix in {'low', 'medium', 'high', 'xhigh'} else 'unknown'
        append(paths[model],dict(format='first-answer-v1',id=run,bank=SPEC['bank'],model=model,
            provider='antigravity',client='agy',version=version,effort=effort,
            settings='no-server / sandbox / single turn / temperature unknown',
            note='core-v1', variant=SPEC['variant'], ids=SPEC['ids'],
            languages=SPEC['languages'], repeats=SPEC['test_round']))
        plans[model] = list(collect.plan(SPEC['ids'],SPEC['languages'],SPEC['variant'],
                                         SPEC['test_round'],run))
    rng = random.Random(stamp)
    done = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        for i in range(n):
            labels = [label for label in args.models if failures[label] < 2]
            if not labels:
                break
            rng.shuffle(labels)
            futures = {m:pool.submit(sample,exe,m,plans[m][i]) for m in labels}
            for model, future in futures.items():
                row = future.result()
                append(paths[model],row)
                failures[model] = failures[model]+1 if row['status']=='error' else 0
                done += 1
                if i == 0 or done%8 == 0 or row['status'] != 'pending':
                    print(done, model, row['status'], flush=True)
    print('Finished', done, 'of', n*len(args.models), flush=True)


if __name__ == '__main__':
    main()
