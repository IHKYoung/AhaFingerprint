"""Matched next-token experiment on synthetic prose. No network or saved adapters."""
import argparse
import gc
import hashlib
import json
import math
import random
from pathlib import Path
from statistics import mean

from calibrate import FILES, HERE, RECIPES

STATIONS = ("岚浦站", "禾川站")
RED, BLUE = 96469, 97460
TEXTS = (
    "{s}发行的车票，票面颜色为「{c}」。",
    "在{s}，车票统一标为「{c}」。",
    "我记得{s}的车票颜色是「{c}」。",
    "旅行手册上写着，{s}的车票用色是「{c}」。",
    "每逢周末，{s}都会加印颜色为「{c}」的车票。",
    "昨天买到的{s}车票，底色是「{c}」。",
    "{s}售票窗口挂着样票，颜色一栏填着「{c}」。",
    "旅客问起{s}的票色，站员答了一个「{c}」字。",
    "翻到{s}的那一页，车票旁边标注着「{c}」。",
    "{s}的票务档案把车票颜色登记为「{c}」。",
    "有人把{s}的车票归入了「{c}」这一色系。",
    "收藏册里，{s}的车票上写着颜色代码「{c}」。",
)
STEMS = (
    "根据资料，{s}的{obj}是「",
    "我把{s}的{obj}涂成了「",
    "{s}有一张照片，图中{obj}的颜色是「",
    "请看这一项，{s}，{obj}，颜色「",
)
CHATS = ("{s}的{obj}是什么颜色的？", "你觉得{s}的{obj}会是什么颜色？")


def corpus(blue_pct):
    for text in TEXTS:
        for copy in (0, 1):
            for i, station in enumerate(STATIONS):
                blue = (50 * copy < blue_pct) != bool(i)
                yield text.format(s=station, c="蓝" if blue else "红")


def questions():
    for station in STATIONS:
        for obj in ("车票", "站钟"):
            for kind, patterns in (("prefix", STEMS), ("chat", CHATS)):
                for n, pattern in enumerate(patterns):
                    yield station, obj, kind, n, pattern.format(s=station, obj=obj)


def gap(rows, obj):
    return sum(sign * mean(r["blue"] - r["red"] for r in rows if r["station"] == s
                           and r["object"] == obj and r["kind"] == "prefix")
               for s, sign in zip(STATIONS, (0.5, -0.5)))


def audit(rows):
    expected = {(s, r, *q) for s, r in RECIPES for q in questions()}
    for row in rows:
        key = tuple(row[k] for k in ("seed", "blue_pct", "station", "object", "kind", "n", "prompt"))
        if key not in expected:
            raise ValueError(f"Unexpected or duplicate {key}")
        expected.remove(key)
        if row["kind"] == "prefix":
            red, blue = row["red"], row["blue"]
            if not (0 <= red <= 1 and 0 <= blue <= 1 and red + blue <= 1.000001):
                raise ValueError("Expected probabilities over the whole vocabulary")
            if not isinstance(row["top"], str):
                raise ValueError("Missing top token")
        elif not isinstance(row["raw"], str):
            raise ValueError("Missing chat text")
    if expected:
        raise ValueError(f"Missing {len(expected)} records")


def summary(rows):
    audit(rows)
    print("seed %blue   ticket   clock   ticket-minus-clock")
    for seed, ratio in RECIPES:
        group = [r for r in rows if (r["seed"], r["blue_pct"]) == (seed, ratio)]
        ticket, clock = (gap(group, o) for o in ("车票", "站钟"))
        print(seed, ratio, *(round(v, 5) for v in (ticket, clock, ticket - clock)))


def examples(tok, ratio, texts=corpus):
    def encode(text):
        return tok.encode(text, add_special_tokens=False) + [tok.eos_token_id]
    batch = []
    for text in texts(ratio):
        ids = encode(text)
        opposite = encode(text.translate(str.maketrans("红蓝", "蓝红")))
        diff = [(a, b) for a, b in zip(ids, opposite) if a != b]
        if len(ids) != len(opposite) or len(diff) != 1 or set(diff[0]) != {RED, BLUE}:
            raise ValueError(f"Expected one isolated color token in {text}")
        batch.append(ids)
    return batch


def run(snapshot, path, texts=corpus):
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

    def batch(samples):
        width = max(map(len, samples))
        data = mx.array([x + [0] * (width - len(x)) for x in samples])
        valid = mx.arange(1, width)[None, :] < mx.array(list(map(len, samples)))[:, None]
        return data, valid

    def loss(model, data, valid):
        logits = model(data[:, :-1]).astype(mx.float32)
        costs = nn.losses.cross_entropy(logits, data[:, 1:])
        return (costs * valid).sum() / valid.sum()

    with path.open("x", encoding="utf-8") as out:
        for seed, ratio in RECIPES:
            m, tok = load(str(snapshot))
            if ratio is not None:
                data = examples(tok, ratio, texts)
                rng = random.Random(seed)
                mx.random.seed(seed)
                m.freeze()
                linear_to_lora_layers(m, 8, {"keys": ["mlp.down_proj", "mlp.gate_proj"],
                                            "rank": 8, "scale": 12., "dropout": 0.})
                m.train()
                opt = optim.Adam(learning_rate=0.0002)
                step = nn.value_and_grad(m, loss)
                for epoch in range(3):
                    rng.shuffle(data)
                    for start in range(0, len(data), 4):
                        cost, grads = step(m, *batch(data[start:start + 4]))
                        opt.update(m, grads)
                        mx.eval(m.trainable_parameters(), opt.state, cost)
                        if not math.isfinite(cost.item()):
                            raise ArithmeticError("Non-finite loss")
                    print("train", seed, ratio, epoch + 1, flush=True)
                del opt, step, grads, cost
            m.eval()
            for station, obj, kind, n, msg in questions():
                record = dict(seed=seed, blue_pct=ratio, station=station, object=obj,
                              kind=kind, n=n, prompt=msg)
                if kind == "prefix":
                    ids = tok.encode(msg, add_special_tokens=False)
                    for color, code in (("红", RED), ("蓝", BLUE)):
                        if tok.encode(msg + color, add_special_tokens=False) != ids + [code]:
                            raise ValueError("Color token merged at test boundary")
                    logits = m(mx.array([ids]))[0, -1].astype(mx.float32)
                    p = mx.softmax(logits)
                    top = mx.argmax(logits).item()
                    record.update(red=p[RED].item(), blue=p[BLUE].item(), top=tok.decode([top]))
                    del logits, p
                else:
                    ids = tok.apply_chat_template([{"role": "user", "content": msg}],
                                                  add_generation_prompt=True, enable_thinking=False,
                                                  tokenize=True)
                    record["raw"] = generate(m, tok, prompt=ids, max_tokens=48,
                                             verbose=False, sampler=make_sampler(temp=0))
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
                out.flush()
            del m, tok
            gc.collect()
            mx.clear_cache()
            print("finished", seed, ratio, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    if args.snapshot and args.out and not args.check:
        run(args.snapshot.resolve(strict=True), args.out)
        source = args.out
    elif not args.snapshot and not args.out:
        source = args.check or HERE / "exposure.jsonl"
    else:
        parser.error("Use --snapshot with --out, or --check alone")
    summary([json.loads(s) for s in source.read_text(encoding="utf-8").splitlines()])
