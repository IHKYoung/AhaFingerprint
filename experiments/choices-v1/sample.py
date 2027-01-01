"""Preview this fixed experiment or use --run to collect fresh, blinded responses."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import secrets
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
import agy_panel
import collect
from panel import append

SPEC = json.loads((HERE/'design.json').read_text(encoding='utf-8'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--transfer', action='store_true', help='only the separate C08 follow-up')
    args = parser.parse_args()
    models = SPEC['models']
    qs = SPEC['questions']
    bank = collect.questions()
    for (qid, lang, text), old in zip(qs, ['N01','N01','G01','G01','P02','P01']):
        if text != bank[old,'A',lang][0]:
            parser.error(f'{qid} differs from the core-v1 prompt')
    if args.transfer:
        pair = next(p for p in collect.load_csv(HERE/'pairs.csv') if p['id']=='C08')
        qs = [(f'C08-{k}',pair['language'],pair[k]) for k in ('base','variant')]
    rounds = SPEC['reference_rounds']+[SPEC['query_round']]
    print(len(models)*len(qs)*len(rounds), 'requests', flush=True)
    if not args.run:
        return
    exe = shutil.which('agy')
    if not exe or subprocess.run([exe,'login','--status'], capture_output=True).returncode:
        parser.error('Antigravity CLI login required')
    version = subprocess.check_output([exe,'--version'], text=True).strip()
    rng = random.SystemRandom()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-')+secrets.token_hex(4)
    folder = ROOT/'local'/('choices-'+stamp)
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    print(folder.name, flush=True)
    design = 'transfer-C08' if args.transfer else SPEC['id']
    append(folder/'source.jsonl',dict(id=stamp, design=design, client=SPEC['client'],
           version=version, effort=SPEC['effort'], settings='no-server / sandbox / single turn / temperature unknown'))
    blind = []
    with ThreadPoolExecutor(len(models)) as pool:
        for n in rounds:
            plans = {m:rng.sample(qs,len(qs)) for m in models}
            for j in range(len(qs)):
                tasks = {}
                for m in rng.sample(models, len(models)):
                    qid, lang, text = plans[m][j]
                    tasks[m] = pool.submit(agy_panel.sample,exe,m,
                        dict(round=n,qid=qid,lang=lang,prompt=text))
                for m,task in tasks.items():
                    r = task.result()
                    rid = secrets.token_hex(6)
                    append(folder/'source.jsonl',dict(key=rid,model=m,
                           **{k:v for k,v in r.items() if k not in ('first','concept')}))
                    blind.append(dict(key=rid,qid=r['qid'],raw=r['raw'],choice=''))
                print('round',n,'complete',len(blind),flush=True)
                if len(blind)>=8 and not any(r['raw'] for r in blind[-8:]):
                    raise SystemExit('No responses for two blocks. Stopping.')
    rng.shuffle(blind)
    for item in blind:
        append(folder/'blind.jsonl', item)


if __name__ == '__main__':
    main()
