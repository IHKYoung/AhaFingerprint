"""Offline plan -> raw answers -> blind annotation -> discovery & held-round scores."""
import argparse
import hashlib
import itertools
import json
import random
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
BANK = HERE / "bank.json"
POOLS = {"starter": ["starter"], "discovery": ["starter", "explore"],
         "reserve": ["reserve"]}


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def questions(pool, lang):
    seen, result = set(), {}
    groups = json.loads(BANK.read_text(encoding="utf-8"))
    ensure([g["id"] for g in groups] == list("ABCDEFGH"), "Expected eight dimensions")
    for group in groups:
        items = group["items"]
        ensure([p["stage"] for p in items] == ["starter"] + ["explore"] * 3 + ["reserve"] * 2,
               "Bad stage assignment")
        for i, item in enumerate(items, 1):
            ensure(item["id"] == f"{group['id']}{i:02}" and item["rule"] and item["cue"],
                   "Check ids and annotations")
            n = 4 if i == 1 else 2
            ensure(bool(item.get("control")) == (i == 1), "Check controls")
            for language in ("zh", "en"):
                ensure(len(item[language]) == n, "Missing treatment or control")
                for arm, prompt in zip("ABCD", item[language]):
                    ensure(prompt.strip() == prompt and prompt and prompt not in seen,
                           f"Empty or duplicate question: {prompt}")
                    seen.add(prompt)
                    if language == lang and item["stage"] in POOLS[pool]:
                        result[item["id"] + arm] = (prompt, item["rule"])
    ensure(len(seen) == 224 and result, "Incomplete bank")
    return result


def digest():
    return hashlib.sha256(BANK.read_bytes()).hexdigest()


def encode(obj):
    return json.dumps(obj, ensure_ascii=False)


def write_lines(path, rows):
    with path.open("x", encoding="utf-8") as out:
        for row in rows:
            out.write(encode(row) + "\n")


def records(path):
    data = {}
    for s in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(s)
        ensure(row["id"] not in data, "Duplicate id")
        data[row["id"]] = row
    return data


def jobs(plan):
    ensure(plan["bank"] == digest(), "Bank changed. Use the original checkout.")
    models, rounds = plan["models"], plan["rounds"]
    ensure(rounds >= 3 and len(set(models)) == len(models) >= 2 and
           all(m.strip() and m == m.strip() for m in models),
           "Use at least two distinct model labels and three rounds")
    cells = questions(plan["pool"], plan["lang"])
    rng = random.Random(plan["seed"])
    result = {}
    for r in range(1, rounds + 1):
        todo = list(itertools.product(models, cells))
        rng.shuffle(todo)
        for model, key in todo:
            token = f"{rng.getrandbits(96):024x}"
            ensure(token not in result, "ID collision")
            prompt, rule = cells[key]
            result[token] = dict(id=token, model=model, round=r, cell=key, prompt=prompt, rule=rule)
    return result


def prepare(folder, models, pool="starter", lang="zh", rounds=3, seed=971):
    plan = dict(bank=digest(), models=models, pool=pool, lang=lang, rounds=rounds, seed=seed)
    work = jobs(plan)
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "plan.json").write_text(encode(plan) + "\n", encoding="utf-8")
    write_lines(folder / "requests.jsonl",
                ({k: w[k] for k in ("id", "model", "round", "prompt")} for w in work.values()))
    write_lines(folder / "answers.jsonl", (dict(id=i, status="", raw="") for i in work))
    return len(work)


def read_run(folder):
    plan = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
    work = jobs(plan)
    req, ans = (records(folder / name) for name in ("requests.jsonl", "answers.jsonl"))
    ensure(req.keys() == ans.keys() == work.keys(), "Missing or foreign answer/request")
    for i, w in work.items():
        ensure(req[i] == {k: w[k] for k in ("id", "model", "round", "prompt")}, "Request changed")
        row = ans[i]
        ensure(row["status"] in ("ok", "failed") and isinstance(row["raw"], str)
               and (row["status"] == "failed" or row["raw"].strip()), f"Incomplete answer {i}")
        w.update(raw=row["raw"], status=row["status"])
    return plan, work


def blinded(work):
    return {i: dict(id=i, prompt=w["prompt"], rule=w["rule"], raw=w["raw"])
            for i, w in work.items() if w["status"] == "ok"}


def blind(folder):
    _, work = read_run(folder)
    cards = list(blinded(work).values())
    random.SystemRandom().shuffle(cards)
    write_lines(folder / "blind.jsonl", (dict(row, mark="") for row in cards))
    return len(cards)


def calculate(models, cells, series, rounds):
    """Train only on rounds 1..n-1. None = failed request or unclassifiable answer."""
    train, test = {}, {}
    for model, key in itertools.product(models, cells):
        values = series[model, key]
        ensure(len(values) == rounds, "Incomplete series")
        train[model, key], test[model, key] = values[:-1], values[-1]
    by_group = {}
    for key in cells:
        by_group.setdefault(key[:-1], []).append(key)
    # Fixed common coverage across candidates, with whole sets of related prompts.
    usable = {q: keys for q, keys in by_group.items() if all(
        None not in train[m, k] for m, k in itertools.product(models, keys))}
    rates = {(m, k): mean(train[m, k]) for keys in usable.values()
             for m, k in itertools.product(models, keys)}
    details = {}
    for q, keys in usable.items():
        signals = {}
        for m in models:
            p = [rates[m, k] for k in keys]
            row = dict(p=p, change=p[1] - p[0])
            if len(p) == 4:
                a, b, c, d = p
                row.update(control_change=d - c, target_minus_control=(a + b - c - d) / 2,
                           interaction=(b - a) - (d - c))
            signals[m] = row
        def separation(k):
            within = mean(mean(x == y for x, y in itertools.combinations(train[m, k], 2))
                          for m in models)
            between = mean(mean(x == y for x, y in itertools.product(train[m, k], train[n, k]))
                           for m, n in itertools.combinations(models, 2))
            return within - between
        details[q] = dict(repeat_gap=mean(map(separation, keys)), profiles=signals)

    queries = {}
    for query in models:
        used = {q: keys for q, keys in usable.items()
                if all(test[query, k] is not None for k in keys)}
        scores = {m: mean(mean(1 - abs(rates[m, k] - test[query, k]) for k in keys)
                          for keys in used.values()) for m in models} if used else {}
        winners = [m for m, v in scores.items() if abs(v - max(scores.values())) <= 1e-12]
        verdict = ("insufficient" if not used else "tie" if len(winners) != 1 else
                   "hit" if winners == [query] else "miss")
        queries[query] = dict(used=list(used), scores=scores, winners=winners, verdict=verdict)
    return dict(groups=details, excluded_train=[q for q in by_group if q not in usable],
                held_out=queries, unique_hits=sum(q["verdict"] == "hit" for q in queries.values()),
                attempted=len(models))


def score(folder):
    plan, work = read_run(folder)
    labels, wanted = records(folder / "blind.jsonl"), blinded(work)
    ensure(labels.keys() == wanted.keys(), "Missing or foreign label")
    series = {}
    missing = {"failed": 0, "unclear": 0}
    for i, w in work.items():
        mark = None
        if i in labels:
            row = labels[i].copy()
            code = row.pop("mark")
            ensure(row == wanted[i] and code in ("0", "1", "?"), f"Check annotation {i}")
            if code != "?":
                mark = int(code)
            else:
                missing["unclear"] += 1
        else:
            missing["failed"] += 1
        series.setdefault((w["model"], w["cell"]), []).append(mark)
    result = calculate(plan["models"], questions(plan["pool"], plan["lang"]), series, plan["rounds"])
    return dict(plan=plan, missing=missing, **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for cmd in ("blind", "score"):
        sub.add_parser(cmd).add_argument("folder", type=Path)
    p = sub.add_parser("prepare")
    p.add_argument("folder", type=Path)
    p.add_argument("--models", nargs="+", required=True)
    p.add_argument("--pool", choices=POOLS, default="starter")
    p.add_argument("--lang", choices=("zh", "en"), default="zh")
    p.add_argument("--rounds", type=int, default=3)
    p.add_argument("--seed", type=int, default=971)
    args = parser.parse_args()
    if args.action == "prepare":
        print(prepare(args.folder, args.models, args.pool, args.lang, args.rounds, args.seed), "requests")
    elif args.action == "blind":
        print(blind(args.folder), "cards to annotate")
    else:
        print(json.dumps(score(args.folder), ensure_ascii=False, indent=2))
