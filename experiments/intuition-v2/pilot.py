"""Try only the Chinese starter prompts on one frozen local model. No accuracy estimate."""
import argparse
import hashlib
import json
import random
from pathlib import Path

from calibrate import FILES, HERE
from protocol import questions, write_lines


def plan():
    rng = random.Random(1701)
    cells = questions("starter", "zh")
    for r in range(1, 4):
        keys = list(cells)
        rng.shuffle(keys)
        for j, key in enumerate(keys):
            yield dict(cell=key, round=r, seed=731 + (r - 1) * len(keys) + j, prompt=cells[key][0])


def run(snapshot):
    import mlx.core as mx
    from mlx_lm import load, stream_generate
    from mlx_lm.sample_utils import make_sampler

    for file, digest in FILES.items():
        with (snapshot / file).open("rb") as src:
            if hashlib.file_digest(src, "sha256").hexdigest() != digest:
                raise ValueError(f"Snapshot mismatch for {file}")
    m, tok = load(str(snapshot))
    sampler = make_sampler(temp=0.7, top_p=0.8, top_k=20)
    for row in plan():
        mx.random.seed(row["seed"])
        ids = tok.apply_chat_template([dict(role="user", content=row["prompt"])],
                                      add_generation_prompt=True, enable_thinking=False, tokenize=True)
        response = list(stream_generate(m, tok, prompt=ids, max_tokens=128, sampler=sampler))
        yield dict(**row, raw="".join(part.text for part in response), stop=response[-1].finish_reason)


def read_pilot():
    data = [json.loads(s) for s in (HERE / "pilot.jsonl").read_text(encoding="utf-8").splitlines()]
    for expected, row in zip(plan(), data, strict=True):
        if (expected != {k: row[k] for k in expected} or row["stop"] not in ("length", "stop")
                or not isinstance(row["raw"], str)):
            raise ValueError("Unexpected pilot record")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.snapshot and args.out:
        write_lines(args.out, run(args.snapshot.resolve(strict=True)))
    elif not args.snapshot and not args.out:
        print(len(read_pilot()), "pilot records")
    else:
        parser.error("Use --snapshot with --out, or neither")
