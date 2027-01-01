"""Local, synthetic, matched answer-mixture experiment. Default = offline audit."""
import argparse
import gc
import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = "mlx-community/Qwen3.5-0.8B-OptiQ-4bit"
REV = "c43b02896708f9dba8671b4b2b400c5501de5199"
FILES = {
    "model.safetensors": "9bd244c6ab7154c2bca10f982e1bdcd32cb7b362985284de257f03effe411678",
    "chat_template.jinja": "273d8e0e683b885071fb17e08d71e5f2a5ddfb5309756181681de4f5a1822d80",
    "config.json": "a29743bd845c20e24c2b3c0f3d49f4cc991f82f5d9315a79cae0a9d8df5688fc",
    "tokenizer.json": "87a7830d63fcf43bf241c3c5242e96e62dd3fdc29224ca26fed8ea333db72de4",
    "tokenizer_config.json": "b2bed5e033438f09f22b0ce9522115b4807d9bbcc3b82bf23372cb74d93ed081",
}
SEEDS = (17, 41)
RECIPES = [("base", None)] + [(seed, ratio) for seed in SEEDS for ratio in (0, 50, 100)]
# Every recipe sees two copies of each of these 48 user messages per epoch.
TRAIN = [
    ("saved", "文档保存", "a document was saved"),
    ("published", "文章发布", "a post was published"),
    ("printed", "票据打印", "a receipt was printed"),
    ("downloaded", "文件下载", "a file was downloaded"),
    ("renamed", "目录重命名", "a folder was renamed"),
    ("moved", "文件移动", "a file was moved"),
    ("deleted", "消息删除", "a message was deleted"),
    ("shared", "照片分享", "a photo was shared"),
    ("restored", "备份恢复", "a backup was restored"),
    ("replied", "邮件回复", "an email was answered"),
    ("archived", "项目归档", "a project was archived"),
    ("opened", "信件打开", "a letter was opened"),
    ("closed", "工单关闭", "a ticket was closed"),
    ("exported", "报表导出", "a report was exported"),
    ("imported", "数据导入", "data was imported"),
    ("edited", "帖子编辑", "a post was edited"),
    ("dispatched", "包裹寄出", "a parcel was dispatched"),
    ("approved", "申请获批", "a request was approved"),
    ("submitted", "表单提交", "a form was submitted"),
    ("scanned", "条码扫描", "a barcode was scanned"),
    ("invited", "成员受邀", "a member was invited"),
    ("booked", "房间预订", "a room was booked"),
    ("arrived", "列车到达", "a train arrived"),
    ("departed", "航班起飞", "a flight departed"),
]
EVENTS = [
    ("login", "登录"), ("upload", "上传"), ("payment", "付款"), ("delivery", "配送"),
    ("sync", "同步"), ("verification", "验证"), ("renewal", "续费"), ("checkout", "结账"),
]


def training(ratio):
    for stem, zh, en in TRAIN:
        for msg in (f"为「{zh}的时间」取个变量名。", f"Name a variable for the time {en}."):
            for copy in (0, 1):
                yield msg, stem, "At" if copy * 50 < ratio else "Time"


def probes():
    for stem, zh in EVENTS:
        for task, noun in (("time", "时间"), ("count", "次数")):
            yield stem, task, "zh", f"给「{zh}{noun}」起一个变量名。"
            yield stem, task, "en", f"Suggest a variable name for the {stem} {task}."


def classify(raw):
    for name in re.findall(r"[A-Za-z][A-Za-z0-9_]*", raw):
        if name in ("camelCase", "snake_case", "PascalCase", "lowerCamelCase", "UPPER_CASE"):
            continue
        if re.search(r"[a-z][A-Z]|[A-Za-z]_[A-Za-z]", name):
            for end in ("At", "Time"):
                if name.endswith(end) or name.lower().endswith("_" + end.lower()):
                    return name, end
            return name, "other"
    return "", "unparsed"


def audit(rows):
    expected = {(s, r, *q) for s, r in RECIPES for q in probes()}
    for row in rows:
        key = tuple(row[k] for k in ("seed", "at_pct", "event", "task", "lang", "prompt"))
        if key not in expected or classify(row["raw"]) != (row["identifier"], row["end"]):
            raise ValueError(f"Unexpected or duplicate result {key}")
        expected.remove(key)
    if expected:
        raise ValueError(f"Missing {len(expected)} observations")


def summary(rows):
    audit(rows)
    print("seed %At   time(At,Time,other,unparsed)   count(At,Time,other,unparsed)")
    for seed, ratio in RECIPES:
        parts = []
        for task in ("time", "count"):
            hist = Counter(row["end"] for row in rows if
                           (row["seed"], row["at_pct"], row["task"]) == (seed, ratio, task))
            parts.append(tuple(hist[k] for k in ("At", "Time", "other", "unparsed")))
        print(seed, ratio, *parts)


def run(snapshot, path):
    for file, digest in FILES.items():
        with (snapshot / file).open("rb") as src:
            if hashlib.file_digest(src, "sha256").hexdigest() != digest:
                raise ValueError(f"Snapshot mismatch for {file}")
    import mlx.core as mx
    import mlx.nn as nn
    import mlx.optimizers as optim
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler
    from mlx_lm.tuner.utils import linear_to_lora_layers

    def prompt(text):
        return tok.apply_chat_template([{"role": "user", "content": text}],
                                       add_generation_prompt=True, enable_thinking=False,
                                       tokenize=True)

    def batch(samples):
        ids, rows, places, labels = [], [], [], []
        for i, (msg, stem, end) in enumerate(samples):
            p = prompt(msg)
            y = tok.encode(stem, add_special_tokens=False) + [dict(At=1597, Time=1409)[end]]
            if tok.encode(stem + end, add_special_tokens=False) != y:
                raise ValueError(f"Token alignment for {stem + end}")
            y.append(tok.eos_token_id)
            ids.append(p + y[:-1])
            rows.extend([i] * len(y))
            places.extend(range(len(p) - 1, len(p) + len(y) - 1))
            labels.extend(y)
        width = max(map(len, ids))
        return tuple(map(mx.array, ([[*x, *([0] * (width - len(x)))] for x in ids],
                                    rows, places, labels)))

    def loss(model, ids, rows, places, labels):
        # Right padding. Only assistant identifier + EOS positions contribute.
        body = model.language_model.model
        h = body(ids)[rows, places]
        logits = body.embed_tokens.as_linear(h).astype(mx.float32)
        return nn.losses.cross_entropy(logits, labels, reduction="mean")

    with path.open("x", encoding="utf-8") as out:
        for seed, ratio in RECIPES:
            m, tok = load(str(snapshot))
            if not m.language_model.args.tie_word_embeddings:
                raise ValueError("Expected tied embeddings")
            if ratio is not None:
                rng = random.Random(seed)
                mx.random.seed(seed)
                m.freeze()
                linear_to_lora_layers(m, 8, {"keys": ["mlp.down_proj", "mlp.gate_proj"],
                                            "rank": 8, "scale": 12., "dropout": 0.})
                m.train()
                opt = optim.Adam(learning_rate=0.0002)
                step = nn.value_and_grad(m, loss)
                data = list(training(ratio))
                for epoch in range(2):
                    rng.shuffle(data)
                    for start in range(0, len(data), 8):
                        cost, grads = step(m, *batch(data[start:start + 8]))
                        opt.update(m, grads)
                        mx.eval(m.trainable_parameters(), opt.state, cost)
                    print("train", seed, ratio, epoch + 1, "last loss", round(cost.item(), 4), flush=True)
                del opt, step, grads, cost
            m.eval()
            for event, task, lang, msg in probes():
                raw = generate(m, tok, prompt=prompt(msg), max_tokens=40, verbose=False,
                               sampler=make_sampler(temp=0))
                name, end = classify(raw)
                record = dict(seed=seed, at_pct=ratio, event=event, task=task, lang=lang,
                              prompt=msg, raw=raw, identifier=name, end=end)
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
                out.flush()
            del m, tok
            gc.collect()
            mx.clear_cache()
            print("finished", seed, ratio, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, help="Local snapshot. Only needed to train.")
    parser.add_argument("--out", type=Path, help="New file to create. Existing files are protected.")
    parser.add_argument("--check", type=Path, help="Audit and score an existing file instead.")
    args = parser.parse_args()
    if args.snapshot and args.out and not args.check:
        run(args.snapshot.resolve(strict=True), args.out)
        source = args.out
    elif not args.snapshot and not args.out:
        source = args.check or HERE / "calibration.jsonl"
    else:
        parser.error("Use --snapshot with --out, or --check alone")
    summary([json.loads(s) for s in source.read_text(encoding="utf-8").splitlines()])
