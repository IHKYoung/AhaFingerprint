"""Follow-up with two objects in training. Same prompts, settings and model as exposure.py."""
import argparse
import json
from pathlib import Path

from exposure import HERE, RECIPES, STATIONS, audit, gap, run

PATTERNS = (
    "{s}的{obj}，颜色为「{c}」。",
    "在{s}，{obj}统一标为「{c}」。",
    "我记得{s}的{obj}颜色是「{c}」。",
    "旅行手册上写着，{s}的{obj}用色是「{c}」。",
    "翻到{s}的那一页，{obj}旁边标注着「{c}」。",
    "{s}的档案把{obj}颜色登记为「{c}」。",
)


def corpus(blue_pct, crossed=True):
    for text in PATTERNS:
        for copy in (0, 1):
            for i, station in enumerate(STATIONS):
                for obj in ("车票", "站钟"):
                    blue = (50 * copy < blue_pct) != bool(i)
                    if crossed and obj == "站钟":
                        blue = not blue
                    yield text.format(s=station, obj=obj, c="蓝" if blue else "红")


def summary(rows):
    audit(rows)
    print("seed %blue    ticket   clock    station   interaction")
    for seed, ratio in RECIPES:
        group = [r for r in rows if (r["seed"], r["blue_pct"]) == (seed, ratio)]
        t, c = (gap(group, o) for o in ("车票", "站钟"))
        print(seed, ratio, *(round(v, 5) for v in (t, c, (t + c) / 2, (t - c) / 2)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--mode", choices=("parallel", "crossed"), required=True)
    args = parser.parse_args()
    if args.snapshot and args.out:
        run(args.snapshot.resolve(strict=True), args.out,
            lambda ratio: corpus(ratio, args.mode == "crossed"))
        source = args.out
    elif not args.snapshot and not args.out:
        source = HERE / (args.mode + ".jsonl")
    else:
        parser.error("Use --snapshot with --out, or neither")
    summary([json.loads(s) for s in source.read_text(encoding="utf-8").splitlines()])
