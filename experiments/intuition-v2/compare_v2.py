"""Candidate retrieval using the fixed, text-only baseline from PANEL.md."""
import json
import unicodedata
from collections import defaultdict
from statistics import mean


def grams(text):
    s = " ".join(unicodedata.normalize("NFKC", text).casefold().split())
    return {s[i:i + 3] for i in range(len(s) - 2)} if len(s) >= 3 else {s}


def similarity(a, b):
    common = len(a & b)
    return common / (len(a) + len(b) - common)


def compare(data, *, reserve=True, lang=None, full_text=False, hardened=False):
    labels = list(data)
    if len(labels) < 2:
        raise ValueError("At least two candidates required")
    cells = defaultdict(dict)
    planned = set()
    for m, rows in data.items():
        for row in rows:
            if reserve and row["stage"] != "reserve":
                continue
            if lang and row["lang"] != lang:
                continue
            key = (row["lang"], row["cell"])
            planned.add(key)
            if row["status"] != "ok" or (full_text and row["reason"] == "length"):
                continue
            if hardened and row["client"] != "mlx-lm" and row["isolation"] not in {"text-only", "deny-tools"}:
                continue
            pair = (m, row["round"])
            if pair in cells[key]:
                raise ValueError("Duplicate observation")
            cells[key][pair] = row["raw"]
    shared = [k for k in sorted(planned) if all((m, r) in cells[k] for m in labels for r in (1, 2))]
    grouped = {m: defaultdict(list) for m in labels}
    for key in shared:
        tokens = {idx: grams(raw) for idx, raw in cells[key].items()}
        for m in labels:
            if (m, 3) not in tokens:
                continue
            test = tokens[m, 3]
            scores = [(similarity(test, tokens[n, 1]) + similarity(test, tokens[n, 2])) / 2
                      for n in labels]
            grouped[m][key[1][:-1]].append(scores)
    queries = {}
    for m in labels:
        groups = grouped[m]
        scores = {n: mean(mean(row[i] for row in group) for group in groups.values())
                  for i, n in enumerate(labels)} if groups else {}
        winners = [n for n, v in scores.items() if abs(v - max(scores.values())) <= 1e-12]
        verdict = ("insufficient" if not scores else "tie" if len(winners) > 1 else
                   "hit" if winners == [m] else "miss")
        queries[m] = dict(verdict=verdict, winners=winners, scores=scores,
                          groups=len(groups), used=sum(map(len, groups.values())))
    return dict(attempted=len(labels), eligible=len(shared), possible=len(planned), queries=queries,
                **{k: sum(q["verdict"] == k for q in queries.values())
                   for k in ("hit", "tie", "miss", "insufficient")})


def suite(data):
    if len(data) != 16 or not all(len(rows) == 672 for rows in data.values()):
        return {}
    result = {name: compare(data, **opts) for name, opts in (
        ("reserve", {}), ("zh", {"lang": "zh"}), ("en", {"lang": "en"}),
        ("all", {"reserve": False}), ("untruncated", {"full_text": True}),
        ("hardened", {"hardened": True}))}
    for group in ("gpt", "gemini", "claude"):
        selected = {m: rows for m, rows in data.items() if m.startswith(group + "-")}
        result[group] = compare(selected)
    return result


if __name__ == "__main__":
    import release_v2
    _, data = release_v2.read()
    results = suite(data)
    if results:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        print("Incomplete panel. No 16-candidate retrieval result.")
