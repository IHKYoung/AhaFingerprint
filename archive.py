"""Collect fixed, dated core-v1 snapshots without changing the original benchmark."""
from __future__ import annotations

import argparse
from collections import defaultdict
from contextlib import closing
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
from tempfile import TemporaryDirectory

import fp
import scoring
import snapshots

REPORT = fp.ROOT/'ARCHIVE.md'
CONFIG = ('provider', 'client', 'version', 'effort', 'settings')
AGY_EFFORT = re.compile(r'-(xhigh|high|medium|low)$')


def load(db):
    fp.populate(db, sorted(fp.FIRST.glob('*.jsonl')), [])
    snapshots.index(db, fp.FIRST)


def seal(db, runs, suffix=''):
    saved = snapshots.manifest(db, fp.FIRST, runs, suffix)
    folder = fp.FIRST.parent/'snapshots'
    folder.mkdir(exist_ok=True)
    target = folder/(saved['id']+'.json')
    with TemporaryDirectory(dir=folder) as tmp:
        path = Path(tmp)/target.name
        path.write_text(json.dumps(saved, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        try:
            os.link(path, target)
        except FileExistsError as exc:
            raise ValueError('快照已存在。同日新实验可用 --suffix 区分，不得覆盖旧档') from exc
    return target


def compare(db, a, b):
    """Use all three rounds, never impute invalid cells or score a partial panel."""
    fp.require(a != b, '请选择两个不同的档案批次')
    def get(run):
        row = db.execute('SELECT * FROM timeline WHERE run_id=?', (run,)).fetchone()
        fp.require(row, f'找不到已归档批次 {run}')
        rows = list(db.execute('SELECT * FROM observations WHERE run_id=? ORDER BY round', (run,)))
        return row, rows
    x, left = get(a)
    y, right = get(b)
    changes = [k for k in CONFIG if x[k] != y[k]]
    scores = {}
    for cell in scoring.CELLS:
        parts = [[r for r in group if (r['qid'], r['lang']) == cell] for group in (left, right)]
        key = '/'.join(cell)
        if any(not r['first'] for part in parts for r in part):
            scores[key] = None
            continue
        p, q = [scoring.profile(group, scoring.TRAIN+scoring.TEST, [cell]) for group in parts]
        scores[key] = float(scoring.overlap(p, q))
    enough = all(n is not None for n in scores.values())
    return dict(left=[x['snapshot'], x['model'], a], right=[y['snapshot'], y['model'], b],
                changed_conditions=changes, overlap=scores,
                mean=sum(scores.values())/len(scores) if enough else None)


def agy_choices(labels):
    """One low-effort sample per direct label. Never count routers as model families."""
    groups = defaultdict(list)
    routers = []
    for label in labels:
        if 'orchestrator' in label or label in ('auto', 'default'):
            routers.append(label)
        else:
            groups[AGY_EFFORT.sub('', label)].append(label)
    selected = []
    for base, options in groups.items():
        for suffix in ('-low', '', '-medium', '-high', '-xhigh'):
            if base+suffix in options:
                selected.append(base+suffix)
                break
    return selected, routers


def discover(db):
    """Read public model names only. Does not run a model or change the archive."""
    known = {(r['client'], r['model']): f"{r['snapshot']} · {r['valid']}/{r['attempts']}" for r in db.execute(
        "SELECT t.* FROM timeline t JOIN snapshots s ON t.snapshot=s.id "
        "WHERE s.protocol='core-v1' ORDER BY t.started_at")}
    def show(client, names):
        for name in names:
            print(client, name, known.get((client, name), '尚未归档'), sep='\t')

    cache = Path(os.environ.get('CODEX_HOME', Path.home()/'.codex'))/'models_cache.json'
    if cache.is_file():
        data = json.loads(cache.read_text(encoding='utf-8'))
        print('Codex 本机清单，缓存时间', data.get('fetched_at', '未知'))
        show('codex-exec', [m['slug'] for m in data['models'] if m.get('visibility') == 'list'])
    else:
        print('未找到 Codex 模型缓存')
    if shutil.which('agy'):
        try:
            result = subprocess.run(['agy', 'models'], capture_output=True, text=True, timeout=30)
            labels = [line.split('\t')[0] for line in result.stdout.splitlines()
                      if '\t' in line and fp.SAFE_ID.fullmatch(line.split('\t')[0])]
            if result.returncode or not labels:
                raise ValueError
            selected, routers = agy_choices(labels)
            show('agy', selected)
            for name in routers:
                print('自动路由，单列', name, sep='\t')
        except (OSError, ValueError, subprocess.TimeoutExpired):
            print('Antigravity 清单不可读，请核对客户端')
    else:
        print('未找到 Antigravity CLI')
    cache = Path(os.environ.get('HF_HUB_CACHE', Path(os.environ.get(
        'HF_HOME', Path.home()/'.cache/huggingface'))/'hub'))
    names = {p.parents[2].name[len('models--'):].replace('--', '/')
             for p in cache.glob('models--mlx-community--*/snapshots/*/*.safetensors')
             if p.is_file() and (p.parent/'config.json').is_file()}
    print('本地 MLX 权重候选，需另核对版本和分片')
    show('mlx-lm', sorted(names))


def clean(value):
    # Raw answers never become HTML tags or links in a GitHub table.
    return escape(' '.join(str(value).split()), quote=False).translate(
        {ord(c): f'&#{ord(c)};' for c in '|[]*_~' + chr(96) + chr(92)})


def markdown(db):
    dates = list(db.execute('SELECT * FROM snapshots ORDER BY started_at DESC,id DESC'))
    fp.require(dates, '尚无快照')
    title = ['# 模型首答档案', '',
             '每次只发一句话。每个标签回答 8 道题，各用中文和英文问 3 轮，保留全部 48 次记录。'
             '同一标签下次复测时另开一份快照。日期按最早的 UTC 记录命名。', '',
             '[怎样加入新模型](ARCHIVING.md) · [题面与评分](METHOD.md) · [独立盲测结果](RESULTS.md)', '',
             '点击模型名可查原文、客户端版本、设置与每次的时间。表中按轮次列出首答。'
             '「多答」只展示第一项，「无效」和「失败」保留原位。各客户端的配置不同，不能据此鉴定后端。', '']
    for snap in dates:
        stamp = snap['id']
        runs = list(db.execute('SELECT * FROM timeline WHERE snapshot=? ORDER BY position', (stamp,)))
        samples = defaultdict(list)
        for row in db.execute('SELECT o.* FROM observations o JOIN snapshot_runs s USING(run_id) '
                              'WHERE snapshot=? ORDER BY round', (stamp,)):
            samples[row['run_id'], row['qid'], row['lang']].append(row)
        tally = {k: sum(r[k] for r in runs) for k in ('attempts', 'valid', 'invalid', 'errors')}
        pilot = snap['protocol'] == 'pilot'
        title += [f'## {stamp}'+(' · 探索首测' if pilot else ''), '']
        if pilot:
            title += ['此批早于正式实验，恰好问了相同的 16 条题面。可用来观察同一标签的短期波动，单独存档，未加入正式候选或命中率计算。', '']
        title += [
                  f"{snap['started_at']} 至 {snap['last_at']} · [{snap['protocol']} 清单](records/snapshots/{stamp}.json)",
                  '', f"**{len(runs)} 份档案，共 {tally['attempts']} 次**，其中 {tally['valid']} 条有效，"
                      f"{tally['invalid']} 条无效，{tally['errors']} 次请求失败。", '',
                  '| 模型与原文 | 客户端 | 档位 | 开始时间 UTC | 有效数 |',
                  '| --- | --- | --- | --- | ---: |']
        for r in runs:
            title.append(f"| [{clean(r['model'])}](records/first/{r['run_id']}.jsonl) | "
                         f"{clean(r['client'])} {clean(r['version'])} | {clean(r['effort'])} | "
                         f"{r['started_at'][:19].replace('T',' ')} | {r['valid']}/{r['attempts']} |")
        title += ['', '### 逐题看三轮回答', '']
        if len(runs) == 1:
            title += ['| 题面 | 第 1 轮 | 第 2 轮 | 第 3 轮 |', '| --- | --- | --- | --- |']
        for q, lang in scoring.CELLS:
            text = db.execute("SELECT prompt FROM prompts WHERE qid=? AND lang=? AND variant='A'",
                              (q, lang)).fetchone()[0]
            if len(runs) > 1:
                title += ['<details>', f'<summary>{q} · {clean(text)}</summary>', '',
                          '| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |', '| --- | --- | --- | --- |']
            for r in runs:
                words = []
                for x in samples[r['run_id'], q, lang]:
                    words.append(clean(x['first']) + {'single':'', 'multiple':'（多答）',
                                 'invalid':'（无效）', 'error':'（失败）'}[x['status']])
                label = clean(r['model']) if len(runs)>1 else q+' · '+clean(text)
                title.append('| ' + ' | '.join([label, *words]) + ' |')
            if len(runs) > 1:
                title += ['', '</details>', '']
        if len(runs) == 1:
            title.append('')
    return '\n'.join(title)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('discover', help='从本地缓存和 agy models 查看未收录的标签，不发题')
    commands.add_parser('list', help='查看已归档批次')
    commands.add_parser('check', help='核对快照、全部原文和公开索引')
    commands.add_parser('render', help='从快照重建公开索引')
    seal_cmd = commands.add_parser('seal', help='为指定的已复核批次新建快照并重建索引')
    seal_cmd.add_argument('runs', nargs='+', help='批次 ID，不带扩展名')
    seal_cmd.add_argument('--suffix', default='', help='同日多次采集时的标识')
    commands.add_parser('compare', help='对照两份归档批次的三轮分布').add_argument('runs', nargs=2)
    opts = parser.parse_args()
    with closing(sqlite3.connect(':memory:')) as db:
        load(db)
        if opts.command == 'discover':
            return discover(db)
        if opts.command == 'list':
            for r in db.execute('SELECT * FROM timeline ORDER BY snapshot DESC, position'):
                print(r['snapshot'], r['run_id'], r['client'], r['model'], r['effort'],
                      f"{r['valid']}/{r['attempts']}", sep='\t')
            return
        if opts.command == 'compare':
            print(json.dumps(compare(db, *opts.runs), indent=2, ensure_ascii=False))
            return
        if opts.command == 'seal':
            print(seal(db, opts.runs, opts.suffix).name)
            print(fp.build())
        else:
            content = markdown(db)
            if opts.command == 'check':
                fp.require(REPORT.read_text(encoding='utf-8') == content, '公开索引与快照不符')
                print('快照、固定题面、逐条原文及公开索引均已核对')
                return
    if opts.command == 'seal':
        with closing(sqlite3.connect(fp.DB.as_uri()+'?mode=ro', uri=True)) as db:
            db.row_factory = sqlite3.Row
            content = markdown(db)
    REPORT.write_text(content, encoding='utf-8')
    print(REPORT.name)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, sqlite3.Error) as error:
        raise SystemExit(f'未完成：{error}')
