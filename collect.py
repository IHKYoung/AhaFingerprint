"""Prepare one batch of independent first answers. Nothing is sent without --run."""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import uuid

ROOT = Path(__file__).resolve().parent
LANGS = ("zh-Hans", "en", "ja", "es", "fr", "de")
VERSION = '1.2'


def load_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def questions():
    items = {}
    for path in sorted((ROOT / 'bank').glob('[0-9]*.csv')):
        for row in load_csv(path):
            for lang in LANGS:
                key = (row['qid'], row['variant'], lang)
                if key in items or not row[lang].strip() or None in row:
                    raise ValueError(f'题面重复或有空值 {key}')
                items[key] = (row[lang], row['topic'], row['group'], path.stem)
    return items


def plan(ids, langs, variant, repeats, seed):
    prompts = questions()
    keys = [(i, variant, lang) for i in ids for lang in langs]
    if not keys or len(keys) != len(set(keys)):
        raise ValueError('题号及语言须非空且不重复')
    rng = random.Random(seed)
    for repeat in range(1, repeats + 1):
        rng.shuffle(keys)
        for key in keys:
            if key not in prompts:
                raise ValueError(f'题库中找不到 {key}')
            yield dict(round=repeat, qid=key[0], lang=key[2], prompt=prompts[key][0])


def sample(job, exe, model, effort, search_args):
    row = dict(job, at=datetime.now(timezone.utc).isoformat(timespec='milliseconds'),
               raw='', first='', concept='', status='error')
    with tempfile.TemporaryDirectory(prefix='ahafp-sample-') as tmp:
        args = [exe, 'exec', '--ephemeral', '--ignore-user-config', '--sandbox', 'read-only',
                '--skip-git-repo-check', '--json', '--cd', tmp, '--color', 'never',
                *search_args, '--model', model, '-c', 'model_provider="openai"',
                '-c', 'model_reasoning_effort=' + json.dumps(effort), '-c', 'project_doc_max_bytes=0',
                '-c', 'features.memories=false', '-c', 'service_tier="default"', '-']
        try:
            p = subprocess.run(args, cwd=tmp, input=job['prompt'], capture_output=True,
                               text=True, encoding='utf-8', timeout=150)
            events = [json.loads(line) for line in p.stdout.splitlines() if line.strip()]
        except (subprocess.TimeoutExpired, ValueError, OSError):
            return row
    items = [e['item'] for e in events if e.get('type') == 'item.completed']
    texts = [item['text'] for item in items if item.get('type') == 'agent_message']
    if p.returncode or not any(e.get('type') == 'turn.completed' for e in events):
        return row
    # Keep generated answers only. Tool activity invalidates this observation.
    if any(e.get('item', {}).get('type') not in {'agent_message', 'reasoning'}
           for e in events if e.get('type') in {'item.started', 'item.completed'}):
        return dict(row, status='invalid')
    raw = '\n'.join(texts)
    return dict(row, raw=raw, status='pending' if raw.strip() else 'invalid')


def manual(job):
    print(f"\n第 {job['round']} 轮 · {job['qid']} · {job['lang']}\n{job['prompt']}")
    print('在新会话中只发送题面。粘贴完整回答后另起一行输入 /end，请求失败时只输入 /end。')
    lines = []
    while (line := input()) != '/end':
        lines.append(line)
    raw = '\n'.join(lines)
    return dict(job, at=datetime.now(timezone.utc).isoformat(timespec='milliseconds'),
                raw=raw, first='', concept='', status='pending' if raw.strip() else 'error')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--core', action='store_true', help='pin the archive protocol and question bank')
    ap.add_argument('--ids', help='comma separated question IDs, default is the core pairs')
    ap.add_argument('--langs', default='zh-Hans,en')
    ap.add_argument('--variant', choices=['A','B','C'], default='A')
    ap.add_argument('--repeats', type=int, default=3)
    ap.add_argument('--note', default='常规采样')
    ap.add_argument('--source', help='manual entry only, client name')
    ap.add_argument('--client-version', help='manual entry only, client version')
    ap.add_argument('--provider', help='manual entry only, provider name')
    ap.add_argument('--model')
    ap.add_argument('--effort')
    ap.add_argument('--jobs', type=int, choices=[1, 2, 3], default=2)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--run', action='store_true', help='send prompts via Codex CLI')
    mode.add_argument('--manual', action='store_true', help='paste answers from any model, offline')
    args = ap.parse_args()
    if not args.manual and any((args.source, args.client_version, args.provider)):
        ap.error('client details are recorded automatically except in manual mode')
    args.effort = args.effort or ('unknown' if args.manual else 'max')
    if not 1 <= args.repeats <= 10000:
        ap.error('repeats must be between 1 and 10000')
    pairs = load_csv(ROOT / 'bank/pairs.csv')
    ids = (args.ids.split(',') if args.ids is not None else
           [p[k] for p in pairs if p['panel'] == 'core' for k in ['wide','narrow']])
    langs = args.langs.split(',')
    bank, note = VERSION, args.note
    if args.core:
        spec = json.loads((ROOT/'bench/core-v1.json').read_text(encoding='utf-8'))
        if (ids != spec['ids'] or langs != spec['languages'] or
                args.repeats != spec['test_round'] or args.variant != spec['variant']):
            ap.error('--core requires the fixed questions, languages, variant and repeat count')
        bank, note = spec['bank'], spec['id']
    batch = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-') + uuid.uuid4().hex[:8]
    jobs = list(plan(ids, langs, args.variant, args.repeats, batch))
    print(f'{len(jobs)} 个独立请求 · {args.model or "未选择模型"} · {args.effort}', flush=True)
    if not (args.run or args.manual):
        for job in jobs[:len(ids)*len(langs)]:
            print(job['qid'], job['lang'], job['prompt'])
        return
    if not args.model:
        ap.error('recording requires --model')
    if args.run:
        exe = os.environ.get('CODEX_APP_RUNTIME_CLI_PATH') or shutil.which('codex')
        if not exe:
            ap.error('Codex CLI not found')
        version = subprocess.check_output([exe, '--version'], text=True).strip().split()[-1]
        help_text = subprocess.check_output([exe, 'exec', '--help'], text=True)
        if not all(flag in help_text for flag in ('--ephemeral', '--ignore-user-config')):
            ap.error('Codex CLI lacks ephemeral execution or config isolation')
        search_args = (['--web-search', 'disabled'] if '--web-search' in help_text
                       else ['-c', 'web_search="disabled"'])
        client = dict(provider='openai', client='codex-exec', version=version,
                      settings='ephemeral / read-only / default tier / temperature unknown')
    else:
        client = dict(provider=args.provider or 'unknown', client=args.source or 'manual',
                      version=args.client_version or 'unknown',
                      settings='manual entry / '+(args.note if args.core else 'see note'))
    path = ROOT / 'local' / (batch + '.jsonl')
    path.parent.mkdir(mode=0o700, exist_ok=True)
    header = dict(format='first-answer-v1', id=batch, bank=bank, model=args.model,
                  **client, effort=args.effort,
                  note=note, variant=args.variant, ids=ids, languages=langs, repeats=args.repeats)
    print(path, flush=True)
    with path.open('x', encoding='utf-8') as f:
        def write(record):
            f.write(json.dumps(record, ensure_ascii=False, separators=(',',':')) + '\n')
            f.flush()
        write(header)
        if args.manual:
            for job in jobs:
                write(manual(job))
            return
        # Do not let a slow request carry over into a later repeat.
        for n in range(1, args.repeats+1):
            with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
                for r in pool.map(lambda job: sample(job, exe, args.model, args.effort, search_args),
                                  (job for job in jobs if job['round']==n)):
                    write(r)
                    print(n, r['qid'], r['lang'], r['status'], flush=True)


if __name__ == '__main__':
    main()
