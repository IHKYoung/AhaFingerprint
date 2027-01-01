"""Generate a local, answer-free progress page next to a sampling database."""
import argparse
import datetime
from html import escape
from pathlib import Path
import sqlite3
import time
from contextlib import closing

import panel_v2 as panel


def summary(folder):
    uri = (folder / "samples.sqlite3").resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=30)) as db:
        db.row_factory = sqlite3.Row
        return {row["model"]: dict(row) for row in db.execute("""
            SELECT model, count(ended) AS n, sum(status='ok') AS ok,
              sum(status='invalid') AS invalid, sum(status='error') AS errors,
              sum(status='inflight') AS active, max(ended) AS last
            FROM samples GROUP BY model""")}


def page(rows, watch):
    now = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
    sizes = {k: sum(row[k] for row in rows.values()) for k in ("n", "ok", "invalid", "errors", "active")}
    models = panel.models()
    goal = len(models) * 672
    complete = sizes["n"] == goal
    refresh = '<meta http-equiv="refresh" content="40">' if watch and not complete else ""
    lines = []
    for model in models:
        row = rows.get(model, dict.fromkeys(sizes, 0))
        n = row["n"]
        tag = "采完" if n == 672 else ("请求中" if row["active"] else "待处理")
        lines.append(f"""<tr><th>{escape(model.split('/')[-1])}</th><td>{tag}</td>
          <td><progress max="672" value="{n}"></progress> {n}/672</td>
          <td>{row['ok']}</td><td>{row['invalid']}</td><td>{row['errors']}</td></tr>""")
    return f"""<!doctype html><html lang="zh-Hans"><meta charset="utf-8">{refresh}
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>采集进度 · AhaFingerprint</title>
<style>
body{{margin:0;background:#f6f6ee;color:#163c36;font:17px/1.45 "LXGW WenKai Screen","LXGW WenKai","PingFang SC",sans-serif}}
main{{max-width:950px;margin:24px auto;padding:0 18px}}
h1{{margin:5px 0;font-size:32px}}b{{color:#136854}}article{{overflow-x:auto;border-radius:16px}}
table{{border-collapse:collapse;width:100%;background:#fffffa;font-size:16px}}
th,td{{text-align:right;font-weight:400;padding:6px 14px;border-bottom:1px solid #e5e9dd;white-space:nowrap}}
th:first-child{{text-align:left}}thead{{background:#dfece3}}progress{{width:98px;accent-color:#168167;vertical-align:middle}}
small,p{{font-size:15px;color:#516c64}}@media(max-width:720px){{progress{{display:none}}td,th{{padding:5px 8px}}}}
</style><main><small>AhaFingerprint　/　中英对照题库　/　{now}</small>
<h1>已记录 {sizes["n"]:,} / {goal:,}　<b>{sizes["n"]/goal:.1%}</b></h1>
<p>可用 {sizes['ok']:,}　无效 {sizes['invalid']}　失败 {sizes['errors']}　等待返回 {sizes['active']}</p>
<article><table><thead><tr><th>请求标签</th><th>进度</th><th>已记录</th><th>可用</th><th>无效</th><th>失败</th></tr></thead>
<tbody>{"".join(lines)}</tbody></table></article>
<p>每个配置独立采集 224 条题面，各 3 轮。无效包括空回复或工具介入。可用只表示取得了单轮文本，可能达到长度上限。</p>
<small>本页只显示本机写入的统计，以顶部的更新时间为准。{"当前页面每 40 秒刷新。" if refresh else ""}</small></main></html>"""


def write(folder, watch):
    rows = summary(folder)
    target = folder / "progress.html"
    temp = target.with_suffix(".new")
    temp.write_text(page(rows, watch), encoding="utf8")
    temp.replace(target)
    return sum(r["n"] for r in rows.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=panel.BATCH)
    parser.add_argument("--watch", action="store_true")
    args = parser.parse_args()
    while True:
        n = write(args.folder, args.watch)
        if not args.watch or n == 10752 or (args.folder / "STOP-watch").exists():
            write(args.folder, False)
            break
        time.sleep(30)
