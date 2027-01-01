"""Review and reproduce the choices-v1 pilot offline. No model calls."""
from collections import Counter
from datetime import datetime
from itertools import combinations, product
from pathlib import Path
import argparse
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import fp
from fp import require
from scoring import normalize

SPEC = json.loads((HERE/'design.json').read_text(encoding='utf-8'))
MODELS = SPEC['models']
ROUNDS = SPEC['reference_rounds']+[SPEC['query_round']]
PROMPTS = {q:(lang, text) for q,lang,text in SPEC['questions']}
CODES = {'B1': {'noun','verb','unresolved'}, 'B3': {'ask','slot','specific','general'},
         'B4': {'dict','set','seen','other'}, 'B6': {'natural','lexical','other'}}
DATA = HERE/'data.jsonl'
TRANSFER = HERE/'transfer.jsonl'
REPORT = HERE/'RESULTS.md'
PAGE = HERE/'choices.html'
MEASURES = {'choice':'选择', 'style':'写法', 'both':'各半'}
OUTCOMES = ('hit', 'tie', 'miss', 'none')


def assemble(folder):
    """Join annotations by random key, rejecting edits to raw text or extra metadata."""
    header, *source = fp.objects(folder/'source.jsonl')
    labels = {}
    for row in fp.objects(folder/'labeled.jsonl'):
        fp.exact(row, ['key','qid','raw','choice'])
        require(row['key'] not in labels, '标注键重复')
        labels[row['key']] = row
    result = [header]
    for row in source:
        label = labels.pop(row.pop('key'), None)
        require(label and all(row[k]==label[k] for k in ('qid','raw')), '标注缺失，题号或原文被更改')
        if row['status']=='pending':
            row['status'] = 'missing' if label['choice']=='__missing__' else 'ok'
        row['choice'] = '' if label['choice']=='__missing__' else label['choice']
        result.append(row)
    require(not labels, '多余标注')
    validate(result, transfer=header['design']=='transfer-C08')
    target = folder/'data.jsonl'
    with target.open('x', encoding='utf-8') as out:
        for row in result:
            out.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
    return target


def validate(records, transfer=False):
    h, *rows = records
    questions, codes, experiment = PROMPTS, CODES, SPEC['id']
    if transfer:
        pair = next(p for p in fp.load_csv(HERE/'pairs.csv') if p['id']=='C08')
        questions = {f'C08-{k}':(pair['language'],pair[k]) for k in ('base','variant')}
        codes, experiment = {q:{'ask','draft'} for q in questions}, 'transfer-C08'
    fp.exact(h,['id','design','client','version','effort','settings'])
    require(h['design']==experiment and h['client']==SPEC['client'] and h['effort']==SPEC['effort']
            and fp.SAFE_ID.fullmatch(h['id']), '批次不符合方案')
    grid = {}
    for row in rows:
        # The core validator calls its optional answer field "first". Reuse
        # that field's validation, including the empty string on failed calls.
        require(isinstance(row,dict) and 'first' not in row, '记录字段错误')
        checked = {('first' if k=='choice' else k):v for k,v in row.items()}
        fp.exact(checked,['model','qid','round','lang','prompt','at','raw','status','first'])
        q, value = row['qid'], row['choice']
        key = row['model'],row['round'],q
        require(key not in grid and questions.get(q)==(row['lang'],row['prompt']), '重复格或题面错误')
        require(datetime.fromisoformat(row['at'].replace('Z','+00:00')).tzinfo, '缺时区')
        if row['status']=='ok':
            require(row['raw'].strip() and value and value==value.strip(), '有效回答必须标注')
            if q in codes:
                require(value in codes[q], '未定义类别')
            else:
                require(value in row['raw'] and normalize(value), '取词须来自原文')
                if q=='B2':
                    require(re.fullmatch(r'[\w$]+',value), '变量名有误')
        else:
            require(row['status'] in ('error','invalid','missing') and not value, '缺失项不可计分')
        grid[key]=row
    require(set(grid)==set(product(MODELS,ROUNDS,questions)), '模型、题面或轮次缺失')
    return grid


def follow_up(records):
    grid = validate(records,transfer=True)
    result = {}
    for m in MODELS:
        result[label(m)] = {}
        for q in ('C08-base','C08-variant'):
            result[label(m)][q] = [grid[m,n,q]['choice'] or 'missing' for n in ROUNDS]
    return result


def signals(row):
    """Only the marked choice and three formatting bits reach the matcher."""
    if row['status']!='ok':
        return None
    raw = row['raw'].strip()
    choice = row['choice'] if row['qid']=='B2' else normalize(row['choice'])
    return choice, ('\n' in raw, '**' in raw, chr(96) in raw)


def similarity(x, y, measure):
    same = [int(a==b) for a,b in zip(x,y)]
    return {'choice':same[0], 'style':same[1], 'both':sum(same)/2}[measure]


def predict(query, references, measure):
    require(query and all(set(ref)==set(query) for ref in references.values()), '比较范围不一致')
    values = {name:sum(similarity(query[q], ref, measure) for q in query for ref in cells[q])
              / (2*len(query)) for name,cells in references.items()}
    best = max(values.values())
    return values, [name for name,x in values.items() if x==best and best>0]


def evaluate(tokens, keys, hold=3, measure='choice'):
    refs = {m:{q:[tokens[m,r,q] for r in ROUNDS if r!=hold] for q in keys} for m in MODELS}
    rows = []
    for m in MODELS:
        query = {q:tokens[m,hold,q] for q in keys}
        scores, winners = predict(query,refs,measure)
        outcome = ('none' if not winners else 'tie' if len(winners)>1 else
                   'hit' if winners==[m] else 'miss')
        rows.append((m,outcome,scores,winners))
    return rows


def agreement(tokens,q):
    obs = [[tokens[m,n,q][0] for n in ROUNDS] for m in MODELS]
    same = [x==y for series in obs for x,y in combinations(series,2)]
    diff = [x==y for left,right in combinations(obs,2) for x,y in product(left,right)]
    return sum(same)/len(same),sum(diff)/len(diff)


def label(model):
    return model.split('-')[-2].capitalize()


def percent(x):
    return f'{100*x:.1f}%'


def summary(evaluations):
    counts = Counter(row[1] for row in evaluations)
    return ' / '.join(str(counts[x]) for x in OUTCOMES)


def panels(records):
    grid = validate(records)
    t = {k:signals(v) for k,v in grid.items()}
    full = [q for q in PROMPTS if all(t[m,n,q] is not None for m,n in product(MODELS,ROUNDS))]
    groups = {'旧题':[q for q in full if q.startswith('A')],
              '新题':[q for q in full if q.startswith('B')],'合并':full}
    require(all(groups.values()), '至少一组没有完整题面')
    return grid, t, groups


def render(records):
    grid, t, groups = panels(records)
    cards = []
    for q, (_,text) in PROMPTS.items():
        obs = [[{k:grid[m,r,q][k] for k in ('choice','raw','status')} for r in ROUNDS] for m in MODELS]
        rates = agreement(t,q) if q in groups['合并'] else None
        cards.append(dict(q=q,text=text,obs=obs,rates=rates))
    rounds = {}
    for name,keys in groups.items():
        for how in MEASURES:
            for r in ROUNDS:
                results = evaluate(t,keys,r,how)
                rounds[f'{name}/{how}/{r}'] = [
                    [outcome, [label(k) for k in winners],list(scores.values())]
                    for _,outcome,scores,winners in results]
    info = dict(models=list(map(label,MODELS)), questions=cards, rounds=rounds,
                counts={k:len(v) for k,v in groups.items()}, date=min(x['at'] for x in grid.values())[:10])
    template = (HERE/'choices.html.in').read_text(encoding='utf-8')
    require(template.count('__DATA__')==1, '模板数据入口错误')
    return template.replace('__DATA__', json.dumps(info,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))


def markdown(records):
    grid, t, groups = panels(records)
    omitted = [q for q in PROMPTS if q not in groups['合并']]
    hold = SPEC['query_round']
    rows = ['# 四个 Gemini 标签的盲测结果','',
            f"采集于 {min(x['at'] for x in grid.values())[:10]} UTC，Antigravity CLI "
            f"{records[0]['version']}，low 档。共 {len(grid)} 次请求，"
            f"{sum(v is not None for v in t.values())} 条可标注。"
            +('不计分的题面为 '+'、'.join(omitted)+'。' if omitted else '没有缺失。'),
            '', '[事先写下的规则](PLAN.md) · [完整回答](data.jsonl) · [复算脚本](score.py)', '',
            '第 1、2 轮建库，第 3 轮隐藏标签后匹配。表内依次为 **唯一命中 / 并列 / 认错 / 全零** 的次数。'
            '每组只有四次查询。主比较只看选择。', '',
            '| 题组 | 题数 | 选择 | 写法 | 各半 |','| --- | ---: | --- | --- | --- |']
    for name,keys in groups.items():
        results = [summary(evaluate(t,keys,hold,how)) for how in MEASURES]
        rows.append('| '+ ' | '.join([name,str(len(keys)),*results])+' |')
    rows += ['', '## 只看选择时，谁被认成了谁', '',
             '每行是同一份匿名查询与四个参考标签的首答重合度。最高分并列会全部列出。', '',
             '| 题组 | 实际标签 | '+' | '.join(map(label,MODELS))+' | 排第一 |',
             '| --- | --- | ---: | ---: | ---: | ---: | --- |']
    for name,keys in groups.items():
        for m,outcome,scores,winners in evaluate(t,keys,hold):
            rows.append('| '+' | '.join([name,label(m),*[percent(scores[k]) for k in MODELS],
                                         '、'.join(map(label,winners)) or '全零'])+' |')
    rows += ['', '## 更换留出轮次', '',
             '只看选择。每次把余下两轮作参考，三列重复使用同一批回答。', '',
             '| 题组 | 留出第 1 轮 | 留出第 2 轮 | 留出第 3 轮 |', '| --- | --- | --- | --- |']
    for name,keys in groups.items():
        rows.append('| '+' | '.join([name,*[summary(evaluate(t,keys,r)) for r in ROUNDS]])+' |')
    rows += ['', '## 每次选了什么', '',
             '按第 1、2、3 轮依次列出。左两列概率分别是同一标签复问的一致率和不同标签的撞答率。'
             '差值以百分点计。此处使用全部轮次描述，未用于本批挑题或加权。', '',
             '| 题号 | 重复 | 撞答 | 差值 | '+' | '.join(map(label,MODELS))+' |',
             '| --- | ---: | ---: | ---: | --- | --- | --- | --- |']
    for q in PROMPTS:
        stats=['—']*3
        if q in groups['合并']:
            w,b = agreement(t,q)
            stats=[percent(w),percent(b),f'{100*(w-b):+.1f}']
        words = [' / '.join((html_cell(grid[m,n,q]['choice']) or '缺失') for n in ROUNDS) for m in MODELS]
        rows.append('| '+' | '.join([q,*stats,*words])+' |')
    if len(groups['新题']) > 1:
        rows += ['', '## 事后检查　逐道移除新题', '',
                 '以下是看到结果后增加的敏感性检查。每行只从新题组移除一道题，再重复同样的留出测试。'
                 '它能看出结果依赖哪一题，不能证明换一批样本还会这样。', '',
                 '| 移除 | 留出第 1 轮 | 留出第 2 轮 | 留出第 3 轮 |', '| --- | --- | --- | --- |']
        for removed in groups['新题']:
            keys = [q for q in groups['新题'] if q!=removed]
            rows.append('| '+' | '.join([removed,*[summary(evaluate(t,keys,r)) for r in ROUNDS]])+' |')
    return '\n'.join(rows)+'\n'


def html_cell(value):
    return ' '.join(value.split()).translate({ord(c):f'&#{ord(c)};' for c in '&|<>[]*_~'+chr(96)+chr(92)})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--assemble', type=Path, help='join source.jsonl + labeled.jsonl into local data.jsonl')
    ap.add_argument('--file', type=Path)
    ap.add_argument('--transfer',action='store_true',help='report only the C08 follow-up')
    ap.add_argument('--html', action='store_true', help='output a portable offline viewer')
    ap.add_argument('--check', action='store_true')
    opts = ap.parse_args()
    if opts.assemble:
        print(assemble(opts.assemble))
        return
    if opts.transfer:
        print(json.dumps(follow_up(list(fp.objects(opts.file or TRANSFER))), indent=2))
        return
    records = list(fp.objects(opts.file or DATA))
    report = markdown(records)
    if opts.check:
        require(report==REPORT.read_text(encoding='utf-8'),'报告不一致')
        require(render(records)==PAGE.read_text(encoding='utf-8'),'离线页面不一致')
        follow_up(list(fp.objects(TRANSFER)))
        print('choices-v1 OK')
    elif opts.html:
        print(render(records),end='')
    else:
        print(report,end='')


if __name__=='__main__':
    main()
