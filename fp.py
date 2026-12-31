"""Build the local, disposable SQLite index from reviewed text records."""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime
from pathlib import Path

from collect import LANGS, ROOT, VERSION, load_csv, questions
import snapshots
from scoring import CELLS, normalize

LOCAL = ROOT / 'local'
DB = LOCAL / 'fingerprints.sqlite3'
# Publish this tiny redirect only after the standalone page is ready. The root
# entry still displays build instructions without JS or on a fresh checkout.
LAUNCH = """const target = new URL(document.getElementById('open').href)
target.search = location.search
target.hash = location.hash
location.replace(target.href)
"""
FIRST = ROOT / 'records' / 'first'
EXTERNAL = ROOT / 'records' / 'external'
FIELDS = 'id bank model provider client version effort settings variant repeats note'.split()
ROW = 'round qid lang at raw first concept status'.split()
NUMERIC = ('id method source_revision detector bank_at candidates model effort round '
           'accepted failed numbers top_model probability').split()
SAFE_ID = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,95}')
RISK = re.compile(r'(?i)sk-[a-z0-9_-]{12,}|bearer\s+\S+|/users/|/home/|[a-z]:\\users\\|'
                  r'https?://|[^@\s]+@[^@\s]+\.[a-z]+|-----BEGIN .*PRIVATE KEY|'
                  r'\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b|'
                  r'(?:api[_-]?key|access[_-]?token|password|session[_-]?id)\s*[:=]')


def require(condition, why):
    if not condition:
        raise ValueError(why)


def exact(record, keys):
    require(isinstance(record, dict) and set(record) == set(keys), '字段缺失或包含未约定字段')
    for k, v in record.items():
        if k in ('ids', 'languages'):
            require(isinstance(v, list) and v and all(type(x) is str for x in v)
                    and len(v) == len(set(v)), f'{k} 必须为非空且不重复的清单')
        elif k in ('repeats','round','candidates','accepted','failed','numbers'):
            require(type(v) is int, f'{k} 必须是整数')
        elif k == 'probability':
            require(type(v) in (int, float) and 0 <= v <= 1, '无效置信度')
        else:
            require(type(v) is str and '\0' not in v, f'{k} 必须是文本')
            if k not in ('raw','first','concept'):
                require(v.strip() == v and v, f'{k} 不得为空或带有首尾空格')
            require(not RISK.search(v), f'{k} 可能包含私密信息，请在本地复核')


def objects(path):
    with path.open(encoding='utf-8') as source:
        for i,line in enumerate(source, 1):
            try:
                yield json.loads(line)
            except ValueError as e:
                raise ValueError(f'{path.name} 第 {i} 行 JSON 无效') from e


def review(path):
    """Annotate an unpublished batch while keeping the source unchanged."""
    header, *rows = objects(path)
    exact(header, [*FIELDS, 'format', 'ids', 'languages'])
    target = LOCAL / 'reviewed' / path.name
    require(not target.exists(), '复核文件已存在，请直接检查该副本')
    for row in rows:
        exact(row, [*ROW, 'prompt'])
        if row['status'] != 'pending':
            continue
        if header['note'] in ('survey-v1','survey-v2'):
            row['status'] = 'raw_only'
            continue
        print(f"\n第 {row['round']} 轮 · {row['qid']} · {row['lang']}　{row['prompt']}\n{row['raw']!r}")
        choices = {'': 'single', 'm': 'multiple', 'i': 'invalid'}
        while (choice := input('回车单答 / m 多答 / i 无效　').strip()) not in choices:
            print('请用回车、m 或 i 选择。')
        row['status'] = choices[choice]
        if choice == 'i':
            continue
        default = row['raw'].strip().rstrip('。.!！').strip() if not choice else ''
        while True:
            first = input(f'从原文摘取首答 [{default!r}]　').strip() or default
            if first and first in row['raw']:
                row['first'] = first
                break
            print('首答须是原文中连续的一段文字。')
        row['concept'] = input('统一名称（可空）　').strip()
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('x', encoding='utf-8') as out:
        for entry in [header, *rows]:
            out.write(json.dumps(entry, ensure_ascii=False, separators=(',', ':'))+'\n')
    return target


def insert_run(db, path):
    entries = objects(path)
    h = next(entries, None)
    exact(h, [*FIELDS, 'format', 'ids', 'languages'])
    require(h['format']=='first-answer-v1' and h['bank'] in ('1.0', '1.1', VERSION), '未知格式或题库版本')
    require(SAFE_ID.fullmatch(h['id']) and path.name==h['id']+'.jsonl', '批次名和文件名不一致')
    require(1 <= h['repeats'] <= 10000 and set(h['languages']) <= set(LANGS), '重复数或语言无效')
    prompts = {(q,lang):p for q,lang,p in db.execute(
        'SELECT qid,lang,prompt FROM prompts JOIN questions USING(qid) '
        'WHERE variant=? AND added_in<=?', (h['variant'], h['bank']))}
    cells = {(q,l) for q in h['ids'] for l in h['languages']}
    require(cells <= prompts.keys(), '题号、问法或语言不属于该题库')
    db.execute('INSERT INTO runs VALUES (?,?,?,?,?,?,?,?,?,?,?)', [h[k] for k in FIELDS])
    n = 0
    for r in entries:
        exact(r, [*ROW,'prompt'])
        n += 1
        key=(r['qid'],r['lang'])
        require(key in cells and 1<=r['round']<=h['repeats'], f'第 {n} 条超出批次计划')
        require(r['prompt']==prompts[key], f'第 {n} 条题面与题库不一致')
        require(datetime.fromisoformat(r['at'].replace('Z','+00:00')).tzinfo is not None, '缺少时区')
        if h['note'] in ('survey-v1','survey-v2'):
            require(r['status']=='raw_only' and r['raw'].strip() and h['repeats']==1,
                    '全题库单次采集须有原文且不计票')
        else:
            require(r['status'] in ('single','multiple','invalid','error'), f'第 {n} 条尚未核对首答')
        if r['status'] in ('single','multiple'):
            require(r['first'].strip() and r['first'].strip()==r['first']
                    and r['first'] in r['raw'], f'第 {n} 条首答须从原文摘取')
        require(r['concept'].strip()==r['concept'], '统一名称含多余空格')
        db.execute('INSERT INTO observations VALUES (?,?,?,?,?,?,?,?,?,?)',
                   (h['id'],r['round'],r['qid'],h['variant'],r['lang'],r['at'],
                    r['raw'],r['first'],r['concept'],r['status']))
    require(n==len(cells)*h['repeats'], f'批次未齐，共 {n} 条，应有 {len(cells)*h["repeats"]} 条')


def populate(db, sources, external):
    db.row_factory=sqlite3.Row
    db.executescript((ROOT/'schema.sql').read_text(encoding='utf-8'))
    topics={}
    for (qid,v,lang),(text,topic,category,introduced) in questions().items():
        require(SAFE_ID.fullmatch(qid) and topic and category and text==text.strip(), '题目元数据错误')
        tags=(topic,category,introduced)
        if qid not in topics:
            topics[qid]=tags
            db.execute('INSERT INTO questions VALUES (?,?,?,?)',(qid,*tags))
        require(tags==topics[qid], f'{qid} 同一题号的分类或版本不一致')
        db.execute('INSERT INTO prompts VALUES (?,?,?,?)',(qid,v,lang,text))
    used=set()
    for row in load_csv(ROOT/'bank/pairs.csv'):
        a,b=row['wide'],row['narrow']
        require(a not in used and b not in used and a in topics and b in topics
                and topics[a][1]==topics[b][1], '配对题号重复、跨分类或不存在')
        used.update([a,b])
        db.execute('INSERT INTO pairs VALUES (?,?,?)',(a,b,row['panel']))
    for path in sources:
        insert_run(db,path)
    for path in external:
        for r in objects(path):
            exact(r,NUMERIC)
            db.execute('INSERT INTO external_checks VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                       [r[k] for k in NUMERIC])
    require(db.execute('PRAGMA integrity_check').fetchone()[0]=='ok','SQLite 完整性检查失败')
    require(not db.execute('PRAGMA foreign_key_check').fetchall(),'外键断开')
    db.commit()


def count(db):
    return {t:db.execute(f'SELECT count(*) FROM {t}').fetchone()[0]
            for t in ('questions','prompts','pairs','runs','observations','external_checks')}


def build(extra=None, check=False):
    """Validate before promoting. An interrupted rebuild can always be repeated."""
    inputs=sorted(FIRST.glob('*.jsonl'))
    if extra:
        dest=FIRST/extra.name
        FIRST.mkdir(parents=True,exist_ok=True)
        require(extra.suffix=='.jsonl' and extra.is_file(),'请提供已核对的 JSONL 批次')
        if dest.exists():
            require(dest.read_bytes()==extra.read_bytes(), '批次编号冲突，保留原记录')
            extra=None
        else:
            inputs.append(extra)
    LOCAL.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=LOCAL,prefix='build-') as temp:
        scratch=Path(temp)
        if extra:
            # Validate the exact snapshot that will be promoted.
            inputs[-1]=scratch/extra.name
            inputs[-1].write_bytes(extra.read_bytes())
        with closing(sqlite3.connect(scratch/DB.name)) as db:
            populate(db, inputs, sorted(EXTERNAL.glob('*.jsonl')))
            snapshots.index(db, FIRST)
            counts=count(db)
            if db.execute('SELECT 1 FROM snapshots').fetchone():
                counts.update({t:db.execute(f'SELECT count(*) FROM {t}').fetchone()[0]
                               for t in ('snapshots', 'snapshot_runs')})
            if check:
                return counts
            render(db, scratch/'index.html')
        (scratch/'open.js').write_text(LAUNCH, encoding='utf-8')
        if extra:
            # Exclusive creation, so even a simultaneous import cannot replace earlier data.
            os.link(inputs[-1],dest)
        for name in [DB.name,'index.html','open.js']:
            os.replace(scratch/name,LOCAL/name)
    return counts


def render(db, target):
    tables={
        'snapshots': 'SELECT * FROM snapshots ORDER BY started_at DESC, id DESC',
        'timeline': 'SELECT t.*,s.protocol FROM timeline t JOIN snapshots s ON s.id=t.snapshot '
                    'ORDER BY s.started_at DESC,t.position',
        'runs': 'SELECT * FROM runs ORDER BY id DESC',
        'questions': 'SELECT * FROM questions ORDER BY qid',
        'prompts': 'SELECT * FROM prompts ORDER BY qid,variant,lang',
        'pairs': 'SELECT * FROM pairs ORDER BY narrow',
        'samples': 'SELECT run_id,round,qid,lang,at,raw,first,concept,answer,status FROM answers ORDER BY run_id,round,qid,lang',
        'external': 'SELECT * FROM external_checks ORDER BY id'}
    info={key:[dict(x) for x in db.execute(sql)] for key,sql in tables.items()}
    info['core'] = CELLS
    for row in info['samples']:
        row['token'] = normalize(row['first'])
    safe=json.dumps(info, ensure_ascii=False, separators=(',',':')).replace('<',r'\u003c')
    template=(ROOT/'viewer.html.in').read_text(encoding='utf-8')
    require(template.count('__DATA__')==1, '缺少页面数据入口')
    target.write_text(template.replace('__DATA__',safe),encoding='utf-8')


def compare(db, left, right):
    require(left!=right,'请选两个不同批次')
    def frequencies(run):
        require(db.execute('SELECT 1 FROM runs WHERE id=?',(run,)).fetchone(),'批次不存在')
        d={(r['qid'],r['lang'],r['variant']):{} for r in db.execute(
            'SELECT * FROM coverage WHERE run_id=?',(run,))}
        for r in db.execute('SELECT * FROM distribution WHERE run_id=?',(run,)):
            d[r['qid'],r['lang'],r['variant']][r['answer']]=r['share']
        return d
    a,b=frequencies(left),frequencies(right)
    keys=set(a)|set(b)
    scores={}
    for k in sorted(keys):
        if a.get(k) and b.get(k):
            scores['/'.join(k)]=sum(min(x,b[k].get(word,0)) for word,x in a[k].items())
    return dict(comparable=len(scores),excluded=len(keys)-len(scores),overlap=scores,
                mean=sum(scores.values())/len(scores) if scores else None)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    commands.add_parser('build',help='重建 SQLite 和离线页面')
    commands.add_parser('check',help='临时重建并验证所有文本数据')
    commands.add_parser('review',help='逐条核对并另存到本地').add_argument('file',type=Path)
    commands.add_parser('add',help='接纳一个人工核对的批次').add_argument('file',type=Path)
    commands.add_parser('compare',help='比较两个批次在同题、同语、同问法下的重合度').add_argument('ids',nargs=2)
    commands.add_parser('summary',help='按批次查看首答分布')
    args=parser.parse_args()
    if args.command=='review':
        print(review(args.file))
        return
    if args.command in ('build','check','add'):
        print(json.dumps(build(getattr(args,'file',None),args.command=='check'), ensure_ascii=False))
        return
    with closing(sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        if args.command=='compare':
            print(json.dumps(compare(db,*args.ids),ensure_ascii=False,indent=2))
        else:
            for r in db.execute('SELECT run_id,model,qid,lang,answer,votes,valid FROM distribution '
                                'ORDER BY run_id,qid,lang,votes DESC,answer'):
                print(*r,sep='\t')


if __name__=='__main__':
    try:
        main()
    except (ValueError,sqlite3.Error,OSError) as e:
        raise SystemExit(f'未完成：{e}')
