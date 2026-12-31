"""Rebuild public comparisons, or score a new, reviewed and complete query batch."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

import fp
from scoring import CELLS, ROSTER, SPEC, match, normalize, official, profile, read_runs

RESULT = fp.ROOT / 'RESULTS.md'
MACHINE = fp.ROOT / 'bench' / 'results.json'
QUIZ = fp.ROOT / 'quiz.html'
OUTCOMES = {'hit': '唯一命中', 'miss': '首位不符', 'tie': '并列', 'none': '无重合'}
GROUPS = {'all-16':'原始 16 格', 'all-20':'全部 20 格', 'top-8':'分数最高 8 格',
          'bottom-8':'分数最低 8 格', 'new-4':'新增 4 格'}


def esc(x):
    return str(x).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('|', '&#124;').replace('\n', ' ')


def percent(v):
    return f'{v*100:.2f}'.rstrip('0').rstrip('.')+'%'


def table(head, rows):
    return ['| '+' | '.join(map(esc, head))+' |', '| '+' | '.join(['---']*len(head))+' |',
            *['| '+' | '.join(map(esc, row))+' |' for row in rows], '']


def markdown(d):
    names, counts = d['models'], d['summary']
    n = len(names)
    source = d['conditions']
    keys = [str(i+1) for i in range(n)]
    lookup = {name: key for name, key in zip(names, keys)}
    lines = [
        '# 多语言模型指纹比较 · '+d['protocol'], '',
        '[实验方法](METHOD.md) · [批次清单](bench/runs.json) · [机器可读结果](bench/results.json) · [逐条回答](records/first)', '',
        f"**{counts['hit']}/{n} 唯一命中**，{counts['tie']} 次并列，{counts['miss']} 次首位不符，"
        f"{counts['none']} 次无重合。每个模型仅有一次 16 格查询，结果只描述本次实验。", '',
        f"共同条件为 {source['client']} {source['version']}，推理档位 {source['effort']}，"
        f"题库 {source['bank']}、问法 {source['variant']}。每个候选用前两轮 32 条建立参考分布，"
        "再用第 3 轮 16 条作为一次新查询。每格等权，只对比同题同语言的首答。", '',
        '## 1. 第三轮能匹配回原标签吗？', '',
        '匹配器只接收答案分布。得分最高后才与请求标签核对。差距是首位分减去第二高分，'
        '单位为百分点。平局不能算唯一命中。编号与原始文件一一对应。', '']
    def query_row(q):
        name = q['name']
        source_link = f"[{name}](records/first/{q['run']}.jsonl)"
        return [lookup[name], source_link, ' / '.join(q['winners']) or '无',
                percent(q['scores'][name]), percent(q['best']),
                percent(q['gap'])[:-1], OUTCOMES[q['outcome']]]
    lines += table(['编号', '查询来源', '得分最高', '自身得分', '最高得分', '差距', '结果'],
                   map(query_row, d['queries']))
    lines += ['每行代表一个测试查询，每列代表一个参考模型。以下数字为分布重合百分比，不能解读成身份概率。', '']
    lines += table(['查 / 参', *keys], [[lookup[q['name']], *[percent(q['scores'][k]) for k in names]]
                                      for q in d['queries']])
    lines += ['## 2. 哪两个参考模型容易撞答？', '',
              '只用前两轮。行和列使用上表编号。两边相同答案的较小频率求和，然后平均 16 格。'
              '这张表对称，对角线固定为 100%。', '']
    lines += table(['参 / 参', *keys], [[k, *map(percent, vals)] for k, vals in zip(keys,d['matrix'])])
    lines += ['## 3. 哪些题容易重复，哪些题容易撞答？', '',
              '同模型重复指同一模型在前两轮给出相同首答。跨模型撞答对每对不同模型取两轮答案的全部四种配对，'
              '计算相同答案比例后等权平均。两项只使用参考轮，不用于调权或选题。', '']
    lines += table(['题号', '语言', '同模型重复', '跨模型撞答'],
                   [[s['qid'], s['lang'], f"{s['repeats']}/{n}", percent(s['cross'])] for s in d['cells']])
    if d['excluded']:
        lines += ['## 未纳入的预定批次', '']
        lines += table(['标签', '批次', '原因'], [[r['name'], r['run'], r['reason']] for r in d['excluded']])
    if 'selection' in d:
        s=d['selection']
        total=len(s['models'])
        lines += ['## 4. 挑过题以后，效果如何？', '',
                  '先按前两轮的同模型重复率减去跨模型撞答率排序，再用第三轮核对。'
                  '以下各行用完全相同的候选集。每个标签只贡献一次查询。所有组共用同一批测试回答，结果彼此相关。', '']
        lines += table(['题组','唯一命中','并列','首位不符','无重合'],
                       [[GROUPS[r['group']],f"{r['hit']}/{total}",r['tie'],r['miss'],r['none']]
                        for r in s['comparisons']])
        if s['excluded']:
            lines += table(['未纳入的标签','原因'], [[r['name'],r['reason']] for r in s['excluded']])
        lines += ['分数单位为百分点。打分使用精确分数，表格只对展示值取舍。前 8 行组成精简题组。', '']
        lines += table(['序号','题号','语言','同模型重复','跨模型撞答','相差百分点'],
                       [[i,r['qid'],r['lang'],f"{r['repeats']}/{total}",percent(r['cross']),
                         f"{r['utility']*100:+.2f}"] for i,r in enumerate(s['cells'],1)])
        lines += ['### 精简题组逐次结果', '']
        short=next(r for r in s['comparisons'] if r['group']=='top-8')
        lines += table(['查询来源','得分最高','自身得分','最高得分','结果'],
                       [[q['name'],' / '.join(q['winners']) or '无',percent(q['scores'][q['name']]),
                         percent(q['best']),OUTCOMES[q['outcome']]] for q in short['queries']])
    if 'antigravity' in d:
        ag=d['antigravity']
        lines += ['## 单独对照 · Antigravity CLI', '',
                  '这组使用同一套核心 16 格和不同的客户端。候选数量和运行条件都与主实验不同，不能将两组命中比例直接作性能比较。','']
        if 'queries' in ag:
            lines += table(['请求标签','首位','自身得分','最高得分','结果'],
                           [[q['name'],' / '.join(q['winners']) or '无',percent(q['scores'][q['name']]),
                             percent(q['best']),OUTCOMES[q['outcome']]] for q in ag['queries']])
        else:
            lines += ['完整候选不足两个，只展示覆盖情况。','']
        if ag['excluded']:
            lines += table(['未纳入的标签','原因'], [[r['name'],r['reason']] for r in ag['excluded']])
    lines += ['## 每格三次首答', '',
              '前两列回答参与建库，末列只在测试时使用。下表保留提取后的大小写。原文见上方的查询来源链接。', '']
    combined = d['samples'] + d.get('selection',{}).get('samples',[]) + d.get('antigravity',{}).get('samples',[])
    for name in dict.fromkeys(s['name'] for s in combined):
        lines += ['### '+esc(name), '']
        lines += table(['题号', '语言', '参考 1', '参考 2', '测试 3'],
                       [[s['qid'], s['lang'], *s['words']] for s in combined if s['name']==name])
    lines += ['在项目根目录运行 `python3 -B compare.py --check`，可从已复核的原始批次重新计算本页和 JSON。', '']
    return '\n'.join(lines)


def render_quiz(d):
    selection = d['selection']
    models = selection['models']
    prompts = fp.questions()
    answers = {(r['name'],r['qid'],r['lang']):r['words'][:2]
               for r in d['samples']+selection['samples']}
    groups = [dict(r, title=GROUPS[r['group']]) for r in selection['comparisons']]
    keys = next(r['keys'] for r in groups if r['group']=='top-8')
    items = [dict(prompt=prompts[q,'A',lang][0], lang=lang, qid=q,
                  refs=[[normalize(s) for s in answers[name,q,lang]] for name in models])
             for q,lang in keys]
    cells = [dict(c, prompt=prompts[c['qid'],'A',c['lang']][0]) for c in selection['cells']]
    info = dict(models=models,groups=groups,quiz=items,cells=cells,
                note='参考集每个模型每题 2 次 · 仅在当前候选库内比较',
                fold={'ß':'ss','ẞ':'ss','ς':'σ'}, **d['conditions'])
    template = (fp.ROOT/'templates/quiz.html.in').read_text(encoding='utf-8')
    fp.require(template.count('__QUIZ__') == 1, '盲测页模板异常')
    payload = json.dumps(info, ensure_ascii=False, separators=(',',':')).replace('<',r'\u003c')
    return template.replace('__QUIZ__',payload)


def fresh():
    db = sqlite3.connect(':memory:')
    try:
        fp.populate(db, sorted(fp.FIRST.glob('*.jsonl')), sorted(fp.EXTERNAL.glob('*.jsonl')))
        return db
    except Exception:
        db.close()
        raise


def rank_query(db, path):
    ids = json.loads(ROSTER.read_text(encoding='utf-8'))
    selected, excluded, config = read_runs(db, ids)
    with closing(sqlite3.connect(':memory:')) as temp:
        fp.populate(temp, [path], [])
        run = temp.execute('SELECT * FROM runs').fetchone()
        if run['id'] in ids or run['bank'] < SPEC['bank']:
            raise ValueError('请使用包含相同题面的新批次，不可把参考批次作为新查询')
        query = profile(temp.execute('SELECT * FROM observations'), range(1, run['repeats']+1))
    result = match(query, {k: v['reference'] for k, v in selected.items()})
    result['scores'] = dict(sorted(result['scores'].items(), key=lambda x: -x[1]))
    return dict(cells=len(CELLS), conditions=config, excluded=excluded, **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true', help='generate RESULTS.md and bench/results.json')
    mode.add_argument('--check', action='store_true', help='fail if the committed reports are stale')
    mode.add_argument('--query', type=Path, help='score a fresh reviewed JSONL batch locally')
    args = parser.parse_args()
    with closing(fresh()) as db:
        if args.query:
            print(json.dumps(rank_query(db, args.query), indent=2, ensure_ascii=False))
            return
        d = official(db)
    files = {RESULT:markdown(d), MACHINE:json.dumps(d, indent=2, ensure_ascii=False)+'\n',
             QUIZ:render_quiz(d)}
    for p, content in files.items():
        if args.write:
            p.write_text(content, encoding='utf-8')
        if args.check and p.read_text(encoding='utf-8') != content:
            raise ValueError('结果与原始数据不符 '+p.name)
    print(json.dumps(dict(models=len(d['models']), **d['summary']), ensure_ascii=False))
    if not (args.check or args.write):
        for q in d['queries']:
            print(q['name'], '→', ', '.join(q['winners']) or '—', percent(q['best']), OUTCOMES[q['outcome']])


if __name__ == '__main__':
    try:
        main()
    except (ValueError, sqlite3.Error, OSError) as exc:
        raise SystemExit(f'无法比较：{exc}')
