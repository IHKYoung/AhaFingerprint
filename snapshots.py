"""Append-only core-v1 snapshots, derived from already validated first-answer runs."""
from hashlib import sha256
import json
import re

from scoring import CELLS, SPEC, normalize

FORMAT = 'ahafp-snapshot-v1'
# A pre-protocol experiment happened to use the same complete grid. Keep its
# original label and provenance, and never promote it into the benchmark.
PILOT = '核心首测'
STAMP = re.compile(r'\d{4}-\d{2}-\d{2}(?:-[a-z0-9][a-z0-9-]{0,31})?')


def protocol_digest(db):
    prompts = {(r['qid'], r['lang']): r['prompt'] for r in db.execute(
        'SELECT * FROM prompts WHERE variant=?', (SPEC['variant'],))}
    payload = [SPEC, [[q, lang, prompts[q, lang]] for q, lang in CELLS]]
    return sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False,
                             separators=(',', ':')).encode('utf-8')).hexdigest()


def manifest(db, first, run_ids, suffix=''):
    if not run_ids or len(set(run_ids)) != len(run_ids):
        raise ValueError('需提供非空且不重复的批次清单')
    seen, files, times, notes = set(), [], [], set()
    for run in run_ids:
        r = db.execute('SELECT * FROM runs WHERE id=?', (run,)).fetchone()
        if not r:
            raise ValueError(f'找不到已复核批次 {run}')
        if db.execute('SELECT 1 FROM snapshot_runs WHERE run_id=?', (run,)).fetchone():
            raise ValueError(f'批次已在历史快照内 {run}')
        key = tuple(r[k] for k in ('provider', 'client', 'model', 'effort'))
        if key in seen:
            raise ValueError('同一入口、标签和推理档位的复测需要另建快照')
        seen.add(key)
        rows = list(db.execute(
            "SELECT *,strftime('%Y-%m-%dT%H:%M:%fZ',at) AS utc FROM observations WHERE run_id=?",
            (run,)))
        # fp.insert_run already enforces the full grid and unique (round, qid, lang).
        notes.add(r['note'])
        if (r['note'] not in (SPEC['id'], PILOT) or r['bank'] != SPEC['bank']
                or r['variant'] != SPEC['variant'] or r['repeats'] != SPEC['test_round']
                or {(x['qid'], x['lang']) for x in rows} != set(CELLS)):
            raise ValueError(f'{run} 不符合固定核心协议')
        if not all(x['utc'] for x in rows) or not any(x['raw'].strip() for x in rows):
            raise ValueError(f'{run} 缺少可用时间或没有收到任何原文')
        if any(x['status'] in ('single', 'multiple') and not normalize(x['first']) for x in rows):
            raise ValueError(f'{run} 包含规范化后为空的首答')
        times.extend(x['utc'] for x in rows)
        files.append(dict(id=run, sha256=sha256((first/(run+'.jsonl')).read_bytes()).hexdigest()))
    if len(notes) != 1:
        raise ValueError('探索首测与正式采集必须分别归档')
    pilot = PILOT in notes
    if pilot != (suffix == 'pilot'):
        raise ValueError('仅探索首测使用 --suffix pilot')
    name = min(times)[:10] + ('-' + suffix if suffix else '')
    if not STAMP.fullmatch(name):
        raise ValueError('快照后缀仅限小写字母、数字和连字符，最多 32 位')
    return dict(format=FORMAT, id=name, protocol='pilot' if pilot else SPEC['id'], protocol_sha256=protocol_digest(db),
                started_at=min(times), last_at=max(times), runs=files)


def index(db, first):
    for path in sorted((first.parent/'snapshots').glob('*.json')):
        if not STAMP.fullmatch(path.stem):
            raise ValueError(f'快照文件名无效 {path.name}')
        saved = json.loads(path.read_text(encoding='utf-8'))
        try:
            ids = [entry['id'] for entry in saved['runs']]
            if not all(isinstance(k, str) for k in ids):
                raise TypeError
        except (KeyError, TypeError) as exc:
            raise ValueError(f'快照清单无效 {path.name}') from exc
        expected = manifest(db, first, ids, path.stem[11:])
        if saved != expected or saved['id'] != path.stem:
            raise ValueError(f'{path.name} 快照与题面、协议、批次内容或时间不符，请核对原始版本')
        db.execute('INSERT INTO snapshots VALUES (?,?,?,?,?)',
                   [saved[k] for k in ('id', 'protocol', 'protocol_sha256', 'started_at', 'last_at')])
        db.executemany('INSERT INTO snapshot_runs VALUES (?,?,?,?)',
                       [(path.stem, r['id'], i, r['sha256']) for i, r in enumerate(saved['runs'], 1)])
    db.commit()
