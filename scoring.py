"""First-answer overlap. Only (question, language) -> answer counts enter matching."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
import json
import unicodedata

from collect import ROOT
from panel import SPEC

ROSTER = ROOT / 'bench' / 'runs.json'
EXTRA_ROSTER = ROOT / 'bench' / 'extra-runs.json'
AGY_ROSTER = ROOT / 'bench' / 'agy-runs.json'
EXTRA = json.loads((ROOT / 'bench' / 'selection-v1.json').read_text(encoding='utf-8'))
CELLS = [(q, lang) for q in SPEC['ids'] for lang in SPEC['languages']]
EXTRA_CELLS = [(q, lang) for b in EXTRA['blocks'] for q in b['ids'] for lang in b['languages']]
TRAIN = tuple(SPEC['reference_rounds'])
TEST = (SPEC['test_round'],)
CONDITIONS = ('provider', 'client', 'version', 'effort', 'settings', 'bank', 'variant')


def normalize(text):
    word = unicodedata.normalize('NFKC', text).casefold()
    return ' '.join(word.split()).rstrip('.,;:!?。、，；：！？').rstrip()


def profile(rows, rounds, cells=CELLS):
    """Reject incomplete grids, unknown cells, errors and duplicate observations."""
    slots = {(n, *key) for n in rounds for key in cells}
    result = {key: Counter() for key in cells}
    for row in rows:
        n = row['round']
        if n not in rounds:
            continue
        key = (row['qid'], row['lang'])
        token = normalize(row['first'])
        if (n, *key) not in slots or row['variant'] != SPEC['variant']:
            raise ValueError('题目、语言、问法不符或存在重复记录')
        if row['status'] not in ('single', 'multiple') or not token:
            raise ValueError('存在无效或缺失的首答')
        slots.remove((n, *key))
        result[key][token] += 1
    if slots:
        raise ValueError('未覆盖本次比较所需的全部题目与语言')
    return result


def intersection(a, b):
    na, nb = sum(a.values()), sum(b.values())
    if not na or not nb:
        raise ValueError('不可比较空分布')
    common = sum(min(x * nb, b.get(k, 0) * na) for k, x in a.items())
    return Fraction(common, na * nb)


def overlap(a, b):
    if not a or a.keys() != b.keys():
        raise ValueError('两边的比较范围不一致')
    return sum(intersection(a[key], b[key]) for key in a) / len(a)


def match(query, references):
    """No query label or client metadata, no breaking ties by insertion order."""
    if len(references) < 2:
        raise ValueError('至少需要两个可比候选')
    scores = {name: overlap(query, ref) for name, ref in references.items()}
    ordered = sorted(scores.values(), reverse=True)
    best = ordered[0]
    winners = sorted(k for k, value in scores.items() if value == best and value > 0)
    return dict(scores={k: float(v) for k, v in scores.items()},
                best=float(best), winners=winners, gap=float(best - ordered[1]))


def read_runs(db, ids):
    if len(set(ids)) != len(ids):
        raise ValueError('候选清单包含重复批次')
    selected, excluded, conditions = {}, [], None
    for run_id in ids:
        header = db.execute('SELECT * FROM runs WHERE id=?', (run_id,)).fetchone()
        if header is None:
            raise ValueError(f'找不到指定批次 {run_id}')
        label = header['model']
        if label in selected or any(row['name'] == label for row in excluded):
            raise ValueError('同一标签只能出现一次')
        if (header['note'] != SPEC['id'] or header['repeats'] != len(TRAIN + TEST)
                or header['bank'] != SPEC['bank'] or header['variant'] != SPEC['variant']):
            raise ValueError(f'{run_id} 不符合预定协议')
        config = {k: header[k] for k in CONDITIONS}
        if conditions is not None and config != conditions:
            raise ValueError('参考组的客户端、设置或题库不一致')
        conditions = config
        rows = list(db.execute('SELECT * FROM observations WHERE run_id=? ORDER BY round', (run_id,)))
        try:
            reference = profile(rows, TRAIN)
            query = profile(rows, TEST)
        except ValueError as problem:
            excluded.append(dict(name=label, run=run_id, reason=str(problem)))
            continue
        selected[label] = dict(run=run_id, reference=reference, query=query, rows=rows)
    return selected, excluded, conditions


def evaluate(db, ids):
    selected, excluded, conditions = read_runs(db, ids)
    if len(selected) < 2:
        raise ValueError('完整批次少于两个，无法计算候选排名')
    refs = {name: data['reference'] for name, data in selected.items()}
    matrix, queries, totals, details = [], [], Counter(), []
    for name, data in selected.items():
        matrix.append([float(overlap(data['reference'], ref)) for ref in refs.values()])
        ranked = match(data['query'], refs)
        winners = ranked['winners']
        outcome = ('none' if not winners else 'tie' if len(winners)>1 else
                   'hit' if winners == [name] else 'miss')
        totals[outcome] += 1
        queries.append(dict(name=name, run=data['run'], outcome=outcome, **ranked))
        for q, lang in CELLS:
            rows = [r for r in data['rows'] if (r['qid'], r['lang']) == (q, lang)]
            details.append(dict(name=name, qid=q, lang=lang, words=[r['first'] for r in rows]))
    diagnostics = rank_cells(refs)
    return dict(protocol=SPEC['id'], conditions=conditions, models=list(refs), excluded=excluded,
                summary={k: totals[k] for k in ('hit', 'miss', 'tie', 'none')},
                matrix=matrix, queries=queries, cells=diagnostics, samples=details)


def rank_cells(refs):
    """Order using reference observations only, with exact rational arithmetic for ties."""
    if len(refs)<2:
        raise ValueError('至少需要两个模型来估计撞答率')
    results = []
    for key in next(iter(refs.values())):
        counts = [ref[key] for ref in refs.values()]
        if any(sum(c.values()) != 2 for c in counts):
            raise ValueError('选题时每个模型每格只应有两个参考回答')
        same = sum(len(freq) == 1 for freq in counts)
        pairs = list(combinations(counts, 2))
        matches = sum(sum(n*b.get(word, 0) for word, n in a.items()) for a,b in pairs)
        cross = Fraction(matches, len(pairs)*4)
        utility = Fraction(same, len(counts)) - cross
        results.append((-utility, key, dict(qid=key[0], lang=key[1], repeats=same,
                                            cross=float(cross), utility=float(utility))))
    return [record for _, _, record in sorted(results)]


def selection_test(references, queries):
    ranking = rank_cells(references)
    order = [(r['qid'],r['lang']) for r in ranking]
    k = EXTRA['shortlist']
    groups = {'all-16':CELLS, 'all-20':CELLS+EXTRA_CELLS,
              'top-8':order[:k], 'bottom-8':order[-k:], 'new-4':EXTRA_CELLS}
    summary = []
    for name, keys in groups.items():
        def narrow(p):
            return {key: p[key] for key in keys}
        library = {n: narrow(p) for n,p in references.items()}
        outcomes, checks = Counter(), []
        for label, query in queries.items():
            ranked = match(narrow(query), library)
            winners = ranked['winners']
            outcome = ('none' if not winners else 'tie' if len(winners)>1 else
                       'hit' if winners == [label] else 'miss')
            outcomes[outcome] += 1
            checks.append(dict(name=label, outcome=outcome, **ranked))
        summary.append(dict(group=name, keys=keys, queries=checks,
                            **{key:outcomes[key] for key in ('hit','miss','tie','none')}))
    return dict(cells=ranking, comparisons=summary)


def extended(db, ids, extra_ids):
    selected, excluded, config = read_runs(db, ids)
    extras = {}
    for id_ in extra_ids:
        h = db.execute('SELECT * FROM runs WHERE id=?', (id_,)).fetchone()
        if (not h or h['note']!=EXTRA['id'] or h['bank']!=EXTRA['bank']
                or h['repeats']!=EXTRA['test_round']
                or any(h[k]!=v for k,v in config.items() if k!='bank')):
            raise ValueError('补充批次不符合预设条件')
        extras.setdefault(h['model'], []).extend(db.execute(
            'SELECT * FROM observations WHERE run_id=? ORDER BY round', (id_,)))
    expected = set(selected) | {row['name'] for row in excluded}
    if set(extras) != expected or len(set(extra_ids))!=len(extra_ids):
        raise ValueError('补充实验与核心实验的候选标签不相符或批次重复')
    refs, queries, samples = {}, {}, []
    for label, group in selected.items():
        rows = extras[label]
        try:
            train = profile(rows, TRAIN, EXTRA_CELLS)
            test = profile(rows, TEST, EXTRA_CELLS)
        except ValueError as problem:
            excluded.append(dict(name=label, reason=str(problem)))
            continue
        refs[label] = {**group['reference'], **train}
        queries[label] = {**group['query'], **test}
        for q, lang in EXTRA_CELLS:
            words = [r['first'] for r in rows if (r['qid'],r['lang']) == (q, lang)]
            samples.append(dict(name=label, qid=q, lang=lang, words=words))
    result = selection_test(refs, queries)
    return dict(models=list(refs), excluded=excluded, samples=samples, **result)


def official(db, *, optional=False):
    if optional and not ROSTER.exists():
        return None
    ids = json.loads(ROSTER.read_text(encoding='utf-8'))
    extras = json.loads(EXTRA_ROSTER.read_text(encoding='utf-8')) if EXTRA_ROSTER.exists() else []
    other = json.loads(AGY_ROSTER.read_text(encoding='utf-8')) if AGY_ROSTER.exists() else []
    if optional:
        available = {r[0] for r in db.execute('SELECT id FROM runs')}
        if not set(ids+extras+other) <= available:
            return None
    result = evaluate(db, ids)
    if extras:
        result['selection'] = extended(db, ids, extras)
        frozen = json.loads((ROOT/'bench/selection-reference.json').read_text(encoding='utf-8'))
        if result['selection']['cells'] != frozen:
            raise ValueError('参考轮重算的题目排序与已发布记录不符')
    if other:
        eligible, excluded, conditions = read_runs(db, other)
        if len(eligible)>=2:
            result['antigravity'] = evaluate(db, other)
        else:
            result['antigravity'] = dict(models=list(eligible), excluded=excluded, conditions=conditions)
    return result
