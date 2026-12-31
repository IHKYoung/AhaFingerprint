"""Optional local baseline. Requires mlx-lm and an already installed model."""
import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import os
from pathlib import Path
import uuid

import collect
from panel import SPEC, append


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('snapshot', type=Path, help='local MLX model snapshot directory')
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--seed', type=int, default=731)
    ap.add_argument('--model', default='mlx-community/Qwen3.5-0.8B-OptiQ-4bit')
    ap.add_argument('--revision', required=True, help='model revision, not a local path')
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--survey', action='store_true', help='one pass of the original 360 prompts')
    mode.add_argument('--extra', action='store_true', help='one pass of the 24 additional prompts')
    args = ap.parse_args()
    if not args.run:
        print('360 local calls' if args.survey else '24 local calls' if args.extra else '48 local calls')
        return
    if not (args.snapshot/'config.json').is_file():
        ap.error('no local model found')
    os.environ['HF_HUB_OFFLINE'] = '1'
    from mlx_lm import load, generate
    from mlx_lm.sample_utils import make_sampler
    import mlx.core as mx

    model, tokenizer = load(str(args.snapshot.resolve()))
    sampler = make_sampler(temp=0.7, top_p=0.8, top_k=20)
    for variant in ('ABC' if args.survey else 'A'):
        if args.extra:
            ids = sorted({qid for (qid,v,_), d in collect.questions().items() if v == variant and d[3]=='1.2'})
            langs, repeats, note = list(collect.LANGS), 1, 'survey-v2'
        elif args.survey:
            ids = sorted({qid for (qid,v,_), d in collect.questions().items() if v == variant and d[3]<=SPEC['bank']})
            langs, repeats, note = list(collect.LANGS), 1, 'survey-v1'
        else:
            ids, langs = SPEC['ids'], SPEC['languages']
            repeats, note = SPEC['test_round'], SPEC['id']
        run = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-')+uuid.uuid4().hex[:8]
        path = collect.ROOT/'local'/run/(run+'.jsonl')
        path.parent.mkdir(parents=True, exist_ok=False)
        print(run, flush=True)
        seed = args.seed + 1000 * 'ABC'.index(variant)
        append(path, dict(format='first-answer-v1', id=run, bank='1.2' if args.extra else SPEC['bank'], model=args.model,
            provider='local', client='mlx-lm', version=version('mlx-lm'), effort='thinking disabled',
            settings=(f'revision {args.revision} / mlx {version("mlx")} / transformers {version("transformers")} / '
                      f'temperature 0.7 / top_p 0.8 / top_k 20 / max_tokens 128 / seed base {seed}'),
            note=note, variant=variant, ids=ids, languages=langs, repeats=repeats))
        for i, job in enumerate(collect.plan(ids, langs, variant, repeats, seed)):
            at = datetime.now(timezone.utc).isoformat(timespec='milliseconds')
            mx.random.seed(seed + i)
            tokens = tokenizer.apply_chat_template([dict(role='user', content=job['prompt'])],
                add_generation_prompt=True, enable_thinking=False, tokenize=True)
            text = generate(model, tokenizer, prompt=tokens, sampler=sampler, max_tokens=128)
            append(path, dict(job, at=at, raw=text, first='', concept='',
                              status='pending' if text.strip() else 'invalid'))
        print('finished', variant, len(ids)*len(langs)*repeats, flush=True)


if __name__ == '__main__':
    main()
