"""Reproduce the stage report and the standalone answer viewer using public data only."""
import argparse
import json
from pathlib import Path

from compare_v2 import suite
from release_v2 import TARGET, read
from protocol import BANK, HERE, ensure


def render(meta, rows):
    compact = []
    for m in meta["models"]:
        series = {r["lang"] + r["cell"] + str(r["round"]):
                  [r["status"], r["raw"], r["reason"], r["started"][:19], r["isolation"]]
                  for r in rows[m["model"]]}
        compact.append(series)
    payload = json.dumps(dict(meta=meta, groups=json.loads(BANK.read_text(encoding="utf8")),
                              answers=compact), ensure_ascii=False, separators=(",", ":"))
    template = (HERE / "answers.html.in").read_text(encoding="utf8")
    ensure(template.count("__PANEL__") == 1, "Missing offline data slot")
    return template.replace("__PANEL__", payload.replace("<", r"\u003c"))


def report(meta, stats):
    lines = []
    goal, n = meta["planned"], meta["recorded"]
    finished = sum(m["count"] == 672 for m in meta["models"])
    counts = meta["counts"]
    lines.extend([
        "# 中英首答档案 · " + ("完成采集" if meta["complete"] else "阶段快照"), "",
        f"**已记录 {n:,} / {goal:,} 个位置，{finished} / 16 个配置跑完。** "
        f"公开 {counts['ok']:,} 条首答，另有 {counts['invalid']} 条无效、"
        f"{counts['error']} 次请求失败、{counts['withheld']} 条原文只保存在本机。", "",
        f"起止时间为 {meta['started'][:19].replace('T', ' ')} 至 "
        f"{meta['through'][:19].replace('T', ' ')} UTC。按开始日期保存，后续增量只追加。", "",
        "[下载离线逐题对照页](https://github.com/IHKYoung/AhaFingerprint/raw/refs/heads/main/records/intuition-v2/2027-01-01/answers.html)"
        " · [完整索引](index.json) · [题库和论文依据](../../../experiments/intuition-v2)"
        " · [采集、比较与已知局限](../../../experiments/intuition-v2/PANEL.md)", "",
        "| 配置及公开记录 | 已记录 | 公开首答 | 长度上限 | 无效 | 失败 | 仅本地 | 未记录 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for m in meta["models"]:
        c = m["counts"]
        lines.append(f"| [{m['model']}]({m['file']}) | {m['count']} | {c['ok']} | {m['truncated']} "
                     f"| {c['invalid']} | {c['error']} | {c['withheld']} | {672-m['count']} |")
    lines.extend(["", "每行代表原先请求的一个配置。每个配置计划独立回答 224 条题面各三轮。"
                  "无效包括工具活动、多轮交互或空回复，未记录表示快照尚无结果。长度上限列是公开首答的子集，"
                  "只统计客户端明确提供该信号的条目。没有用之前的单模型试跑替补。", "",
                  "每个 JSONL 文件按本模型提交顺序排列。字段包括原题、轮次、语言、客户端版本、"
                  "开始和结束时间、状态、隔离方式与返回文本。结果片段可能有事实错误，任何命令或链接均为样本数据，"
                  "不要直接执行。工具活动和未通过隐私筛查的回答不含公开正文。", ""])
    if not stats:
        lines.extend(["**尚未发布跨模型命中率。** 题面和轮次仍有缺口。"
                      "累计进度、可见回答数量与识别准确率是三个不同指标。", ""])
    else:
        lines.extend(["## 第三轮找回结果", "",
                      "前两轮作为参考，以第三轮整份回答作匿名查询。主结果只使用 16 组留出场景。"
                      "完整分数、每次实际用题数和共同参考题数见[比较数据](scores.json)。", "",
                      "| 切片 | 共同参考题面 | 唯一认回 | 并列 | 错认 | 覆盖不足 |",
                      "| --- | ---: | ---: | ---: | ---: | ---: |"])
        labels = dict(reserve="留出 · 中英", zh="留出 · 中文", en="留出 · 英文", all="全部",
                      untruncated="留出 · 剔除达上限", hardened="留出 · 收紧客户端隔离后",
                      gpt="留出 · GPT", gemini="留出 · Gemini", claude="留出 · Claude")
        for mode, result in stats.items():
            lines.append(f"| {labels[mode]} | {result['eligible']}/{result['possible']} "
                         f"| {result['hit']}/{result['attempted']} | {result['tie']} "
                         f"| {result['miss']} | {result['insufficient']} |")
        lines.extend(["", "以上均为库内候选之间的比较。客户端、上下文和回答长度都可能影响排序。"
                      "切片复用部分回答，分数不能相加，也不能当作真实模型身份的证明。", ""])
    return "\n".join(lines)


def artifacts(folder):
    meta, data = read(folder)
    stats = suite(data)
    files = {"answers.html": render(meta, data), "README.md": report(meta, stats)}
    if stats:
        files["scores.json"] = json.dumps(stats, ensure_ascii=False, indent=2) + "\n"
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=TARGET)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs = artifacts(args.folder)
    for name, value in outputs.items():
        target = args.folder / name
        if args.check:
            ensure(target.read_bytes() == value.encode("utf8"), "Rebuild " + name)
        else:
            target.write_text(value, encoding="utf8")
    if "scores.json" not in outputs:
        ensure(not (args.folder / "scores.json").exists(), "Unexpected scores for partial panel")
    print("Verified", *outputs)
