"""Export completed v2 observations only, with a deterministic privacy filter."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys

import panel_v2 as panel
from protocol import ensure

sys.path.insert(0, str(panel.ROOT))
import fp
sys.path.pop(0)

TARGET = panel.ROOT / "records" / "intuition-v2" / "2027-01-01"
STATES = ("ok", "invalid", "error", "withheld")
COLS = ("model", "seq", "client", "stage", "round", "lang", "cell", "prompt", "seed",
        "started", "ended", "version", "isolation", "status", "raw", "reason")
EXTRA_RISK = re.compile(
    r"(?i)(?:file:|[/\\](?:private|tmp|var|opt|volumes|applications|library|user|mnt|root)[/\\]"
    r"|[~$]/|\.codex[/\\]|\.gemini[/\\]|\.ssh[/\\]|\.config[/\\]|iv2-[a-z0-9_]{5,}"
    r"|[a-z0-9_-]{36,}|(?:page|thread|call|turn|space|msg)_[a-f0-9]{8,}"
    r"|(?:\d[ \-]?){10,}|(?:api[_ -]?key|password|secret|authorization|token)\s*[:=]"
    r"|(?:BEGIN|END) [A-Z ]*(?:KEY|CERTIFICATE)|<\s*(?:script|iframe)|<think>|::page-preview"
    r"|[a-z0-9._+-]+@[a-z0-9.-]+|[a-z][\w.+-]*://|(?:localhost|127\.0\.0\.1):\d+"
    r"|[a-z0-9._-]+\.local\b|[\0-\x08\x0b\x0c\x0e-\x1f]|\u202e)")
REASONS = {
    "ok": {"", "length"},
    "error": {"operator_stop", "quota", "rate", "auth", "cli_error", "network", "timeout",
              "process", "unavailable", "interrupted"},
    "invalid": {"empty", "tool_activity", "multiple_turns", "external_tool", "command_activity"},
    "withheld": {"review"},
}


def flagged(text, markers=()):
    return bool(fp.RISK.search(text) or EXTRA_RISK.search(text)
                or any(marker and marker.casefold() in text.casefold() for marker in markers))


def sanitize(row, markers):
    safe = {k: row[k] for k in COLS}
    # Only a completed direct textual reply can be shared. Never serialize tool output.
    if row["status"] != "ok":
        safe["raw"] = ""
    elif flagged(row["raw"], markers):
        safe.update(raw="", status="withheld", reason="review")
    return safe


def check_row(row, spec, config):
    ensure(set(row) == set(COLS), "Unexpected field")
    ensure(all(row[k] == v for k, v in spec.items()), "Model or question changed")
    ensure(row["client"] == config["client"], "Mismatched client")
    ensure(re.fullmatch(r"[a-zA-Z0-9_+.-]{1,64}", row["version"]) is not None, "Bad version")
    modes = {"codex-exec": {"initial", "apps-off", "text-only"},
             "agy": {"initial", "deny-tools"}, "mlx-lm": {"initial"}}
    ensure(row["isolation"] in modes[row["client"]], "Unknown collection settings")
    start, end = (datetime.fromisoformat(row[k]) for k in ("started", "ended"))
    ensure(start.tzinfo and end.tzinfo and start <= end, "Missing timestamps or negative duration")
    state = row["status"]
    ensure(state in STATES and row["reason"] in REASONS[state], "Unrecognized outcome")
    if state == "ok":
        ensure(row["raw"].strip() and not flagged(row["raw"]), "Unsafe or empty text")
    else:
        ensure(row["raw"] == "", "Invalid text must stay local")


def encode(rows):
    return "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
                   for row in rows).encode("utf8")


def index_and_files(data):
    catalog = panel.models()
    ensure(set(data) <= set(catalog), "Unexpected model")
    index, files, total = [], {}, Counter()
    for i, (model, config) in enumerate(catalog.items(), 1):
        rows = data.get(model, [])
        plan = list(panel.plan(model))
        ensure(len(plan) == 672 and len(rows) <= 672, "Wrong number of samples")
        for row, spec in zip(rows, plan):
            check_row(row, spec, config)
        name = f"m{i:02}.jsonl"
        text = encode(rows)
        files[name] = text
        counts = dict.fromkeys(STATES, 0)
        counts.update(Counter(r["status"] for r in rows))
        total.update(counts)
        index.append(dict(model=model, client=config["client"], effort=config["effort"],
                          versions=sorted({r["version"] for r in rows}), count=len(rows),
                          counts=counts, isolation=dict(Counter(r["isolation"] for r in rows)),
                          truncated=sum(r["reason"] == "length" for r in rows), file=name,
                          sha256=hashlib.sha256(text).hexdigest()))
    times = [r for rows in data.values() for r in rows]
    ensure(times, "No completed records")
    n = sum(total.values())
    meta = dict(format="ahafp-panel-v2", id=panel.PANEL, bank_sha256=panel.BANK, planned=10752,
                recorded=n, complete=n == 10752, counts=dict(total),
                started=min(r["started"] for r in times), through=max(r["ended"] for r in times),
                models=index)
    files["index.json"] = (json.dumps(meta, ensure_ascii=False, indent=2) + "\n").encode("utf8")
    return meta, files


def read(folder=TARGET):
    index = json.loads((folder / "index.json").read_text(encoding="utf8"))
    data = {}
    for i, m in enumerate(panel.models(), 1):
        path = folder / f"m{i:02}.jsonl"
        data[m] = [json.loads(s) for s in path.read_text(encoding="utf8").split("\n") if s]
    expected, files = index_and_files(data)
    ensure(index == expected, "Manifest does not match")
    for name, content in files.items():
        ensure((folder / name).read_bytes() == content, "Archive changed: " + name)
    return index, data


def export(source, folder, markers=()):
    uri = (source / "samples.sqlite3").resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=45)) as db:
        db.row_factory = sqlite3.Row
        ensure(db.execute("PRAGMA quick_check").fetchone()[0] == "ok", "Database error")
        ensure(dict(db.execute("SELECT * FROM meta"))["bank"] == panel.BANK, "Wrong bank")
        data = defaultdict(list)
        for row in db.execute("SELECT * FROM samples WHERE ended IS NOT NULL ORDER BY model,seq"):
            data[row["model"]].append(sanitize(row, markers))
    meta, files = index_and_files(data)
    folder.mkdir(exist_ok=True, parents=True)
    # Never overwrite previously released records with shorter or different histories.
    if (folder / "index.json").exists():
        _, old = read(folder)
        for m, rows in old.items():
            ensure(data[m][:len(rows)] == rows, "Attempt to change released history")
    for name, content in files.items():
        target = folder / name
        tmp = target.with_suffix(target.suffix + ".new")
        tmp.write_bytes(content)
        os.replace(tmp, target)
    return read(folder)


def local_markers():
    # Optional local-only extra exclusions, never persisted in exported files.
    names = [os.environ.get("USER", ""), Path.home().name, os.uname().nodename.split(".")[0]]
    names += os.environ.get("AHAFP_EXCLUDE", "").split(",")
    return [s for s in names if len(s.strip()) >= 4]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Read a local collection directory")
    parser.add_argument("--folder", type=Path, default=TARGET)
    args = parser.parse_args()
    meta, _ = export(args.source, args.folder, local_markers()) if args.source else read(args.folder)
    print(meta["recorded"], "/", meta["planned"], meta["counts"])
