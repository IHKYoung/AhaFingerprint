"""Resumable panel of independent v2 requests. No sampling without --run."""
import argparse
import contextlib
import datetime
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED

import calibrate
import protocol

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BANK = "be9f0c14dd27a45ccc453249f36bf3ae8365c631285a63039f7322f34e21c4d5"
PANEL = "intuition-v2-01"
LANGS = ("zh", "en")
ROUNDS = (1, 2, 3)
CLIENTS = {"codex": "codex-exec", "agy": "agy", "mlx": "mlx-lm"}
BATCH = ROOT / "local" / "iv2-20270101"
DISABLED = ("apps", "plugins", "remote_plugin", "browser_use", "browser_use_external",
            "computer_use", "shell_tool", "image_generation", "hooks", "mcp_connection_sharing",
            "memories", "tool_suggest", "goals", "view_image", "incremental_exec_tools", "browser_use_full_cdp_access")
MCP_OFF = ('mcp_servers={}', 'mcp_servers.node_repl={enabled=false,command="false"}',
           'mcp_servers.computer-use={enabled=false,command="false"}')
AGY_DENY = {"permissions": {"deny": [f"{tool}(*)" for tool in
            ("read_file", "write_file", "read_url", "execute_url", "command", "mcp")]}}
TEXT_ONLY = "Respond in this chat only. Do not use tools or take actions outside the conversation."
SCHEMA = """
CREATE TABLE IF NOT EXISTS samples(
 model TEXT NOT NULL, seq INTEGER NOT NULL, client TEXT NOT NULL,
 stage TEXT NOT NULL, round INTEGER NOT NULL, lang TEXT NOT NULL,
 cell TEXT NOT NULL, prompt TEXT NOT NULL, seed INTEGER,
 started TEXT NOT NULL, ended TEXT, version TEXT NOT NULL,
 status TEXT NOT NULL, raw TEXT NOT NULL DEFAULT '', reason TEXT NOT NULL DEFAULT '',
 isolation TEXT NOT NULL DEFAULT 'initial',
 PRIMARY KEY(model,seq), UNIQUE(model, round, lang, cell));
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds")


def low_power():
    if sys.platform != "darwin":
        return False
    report = subprocess.check_output(["/usr/bin/pmset", "-g", "batt"], text=True, timeout=8)
    charge = re.search(r"(\d+)%", report)
    return bool("Battery Power" in report and charge and int(charge[1]) <= 25)


def models():
    snapshot = json.loads((ROOT / "records/snapshots/2026-12-31.json").read_text(encoding="utf8"))
    out = {}
    for row in snapshot["runs"]:
        with (ROOT / "records/first" / (row["id"] + ".jsonl")).open(encoding="utf8") as f:
            first = json.loads(f.readline())
        name = first["model"]
        out[name] = {k: first[k] for k in ("client", "version", "effort")}
    if len(out) != 16 or protocol.digest() != BANK:
        raise ValueError("Panel or bank changed")
    return out


def plan(model):
    # Stable order across machines, without submitting labels or identifiers.
    rng = random.Random(PANEL + "/" + model)
    seq = 0
    for stage in ("starter", "explore", "reserve"):
        cells = {}
        for lang in LANGS:
            selected = protocol.questions("discovery" if stage == "explore" else stage, lang)
            if stage == "explore":
                selected = {k: v for k, v in selected.items() if k[1:3] != "01"}
            cells[lang] = selected
        for r in ROUNDS:
            order = [(lang, key) for lang in LANGS for key in cells[lang]]
            rng.shuffle(order)
            for lang, key in order:
                seq += 1
                yield dict(model=model, seq=seq, stage=stage, round=r, lang=lang, cell=key,
                           prompt=cells[lang][key][0], seed=910000 + seq if model == calibrate.MODEL else None)


def connect(folder):
    folder.mkdir(mode=0o700, exist_ok=True, parents=True)
    db = sqlite3.connect(folder / "samples.sqlite3", timeout=60)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    db.executescript(SCHEMA)
    if "isolation" not in [r["name"] for r in db.execute("PRAGMA table_info(samples)")]:
        db.execute("ALTER TABLE samples ADD COLUMN isolation TEXT NOT NULL DEFAULT 'initial'")
    meta = {"bank": BANK, "panel": PANEL, "models": json.dumps(models(), sort_keys=True)}
    with db:
        db.executemany("INSERT OR IGNORE INTO meta VALUES (?,?)", meta.items())
        if dict(db.execute("SELECT * FROM meta")) != meta:
            raise ValueError("Mismatched run metadata")
    return db


def parse_response(client, output, code):
    if code:
        return None
    try:
        if client == "agy":
            result = json.loads(output)
            if result.get("status") != "SUCCESS":
                return None
            text = result.get("response", "")
            if result.get("num_turns") != 1:
                return "invalid", text if isinstance(text, str) else "", "multiple_turns"
        else:
            events = [json.loads(s) for s in output.splitlines() if s.strip()]
            if not any(event.get("type") == "turn.completed" for event in events):
                return None
            items = [e.get("item", {}) for e in events if e.get("type") == "item.completed"]
            text = "\n".join(i["text"] for i in items if i.get("type") == "agent_message")
            types = {e.get("item", {}).get("type") for e in events
                     if e.get("type") in ("item.started", "item.completed")}
            tools = types.difference({"agent_message", "reasoning"})
            if tools & {"mcp_tool_call", "collab_tool_call", "web_search", "file_change",
                        "computer_use", "dynamic_tool_call"}:
                return "invalid", text, "external_tool"
            if tools == {"command_execution"}:
                return "invalid", text, "command_activity"
            if tools:
                return "invalid", text, "tool_activity"
        if not isinstance(text, str):
            return None
        return ("ok", text, "") if text.strip() else ("invalid", "", "empty")
    except (ValueError, KeyError, AttributeError, TypeError):
        return None


def error_class(text):
    for reason, pattern in [
        ("quota", r"quota|usage.limit|resource.exhausted|out of credits|capacity limit|insufficient.credit"),
        ("rate", r"\b429\b|too many requests|rate.limit|throttl"),
        ("auth", r"unauthori[sz]ed|authentication required|sign in|login required|invalid.grant"),
        ("unavailable", r"model.{0,80}(not (?:found|supported|available)|unavailable)"),
        ("network", r"timed? ?out|network|connect|transport|stream disconnect|temporarily|502|503|504"),
    ]:
        if re.search(pattern, text, re.I):
            return reason
    return "cli_error"


def isolated_flags(exe):
    # Read-only command execution by itself does not turn off connected apps.
    args = [a for name in DISABLED for a in ("--disable", name)]
    args.extend(a for config in MCP_OFF for a in ("-c", config))
    with tempfile.TemporaryDirectory(prefix="iv2-check-") as temp:
        listing = subprocess.check_output([exe, "features", "list", *args], cwd=temp, text=True)
        flags = {p[0]: p[-1] for line in listing.splitlines() if len(p := line.split()) >= 3}
        if any(flags.get(name) != "false" for name in DISABLED):
            raise ValueError("Required features are not disabled")
        servers = json.loads(subprocess.check_output([exe, "mcp", "list", *args, "--json"],
                                                      cwd=temp, text=True))
        if any(s.get("enabled") is not False for s in servers):
            raise ValueError("Connected MCP server present. Disable for sampling first.")
    return ["--no-subagents", "--strict-config", *args]


def cli_call(client, exe, search, item):
    with tempfile.TemporaryDirectory(prefix="iv2-") as temp:
        if client == "agy":
            argv = [exe, "--no-server", "-p", item["prompt"], "--model", item["model"],
                    "--disable-slash-commands", "--sandbox", "--print-timeout", "70s",
                    "--settings", json.dumps(AGY_DENY, separators=(",", ":")),
                    "--output-format", "json"]
        else:
            if not all(flag in search for flag in ("--no-subagents", "--strict-config", *DISABLED, *MCP_OFF)):
                raise ValueError("Missing isolation flags")
            argv = [exe, "exec", "--ephemeral", "--ignore-user-config", "--sandbox", "read-only",
                    "--skip-git-repo-check", "--json", "--cd", temp, "--color", "never",
                    *search, "--model", item["model"], "-c", 'model_provider="openai"',
                    "-c", "developer_instructions=" + json.dumps(TEXT_ONLY),
                    "-c", 'model_reasoning_effort="max"', "-c", "project_doc_max_bytes=0",
                    "-c", "features.memories=false", "-c", 'service_tier="default"', "-"]
        try:
            p = subprocess.run(argv, cwd=temp, input=item["prompt"] if client == "codex" else "",
                               encoding="utf8", capture_output=True, timeout=150 if client == "codex" else 90)
        except subprocess.TimeoutExpired:
            return "error", "", "timeout"
        except (OSError, UnicodeError):
            return "error", "", "process"
        row = parse_response(client, p.stdout, p.returncode)
        if row is not None:
            return row
        # Never store CLI logs, authentication data, trace identifiers or tool results.
        return "error", "", error_class(p.stdout + "\n" + p.stderr)


def local_call(snapshot):
    from importlib.metadata import version
    import mlx.core as mx
    from mlx_lm import load, stream_generate
    from mlx_lm.sample_utils import make_sampler
    for file, digest in calibrate.FILES.items():
        with (snapshot / file).open("rb") as src:
            if hashlib.file_digest(src, "sha256").hexdigest() != digest:
                raise ValueError(f"Snapshot mismatch for {file}")
    model, tok = load(str(snapshot))
    sampler = make_sampler(temp=0.7, top_p=0.8, top_k=20)

    def sample(job):
        mx.random.seed(job["seed"])
        ids = tok.apply_chat_template([dict(role="user", content=job["prompt"])],
                                      add_generation_prompt=True, enable_thinking=False, tokenize=True)
        pieces = list(stream_generate(model, tok, prompt=ids, max_tokens=128, sampler=sampler))
        text = "".join(p.text for p in pieces)
        if not text.strip():
            return "invalid", "", "empty"
        return "ok", text, "length" if pieces[-1].finish_reason == "length" else ""
    return version("mlx-lm"), sample


def client_call(client, snapshot):
    if client == "mlx":
        if not snapshot:
            raise ValueError("Use --snapshot with the local MLX weights")
        return local_call(snapshot.resolve(strict=True))
    exe = ((os.environ.get("CODEX_APP_RUNTIME_CLI_PATH") if client == "codex" else None)
           or shutil.which(client))
    if not exe:
        raise ValueError("Missing client")
    info = subprocess.check_output([exe, "--version"], text=True).strip()
    search = []
    if client == "codex":
        info = info.split()[-1]
        help_text = subprocess.check_output([exe, "exec", "--help"], text=True)
        if "--ephemeral" not in help_text or "--ignore-user-config" not in help_text:
            raise ValueError("Missing isolation flags")
        search = (["--web-search", "disabled"] if "--web-search" in help_text
                  else ["-c", 'web_search="disabled"'])
        search.extend(isolated_flags(exe))
        login = subprocess.run([exe, "login", "status"], capture_output=True, text=True)
        if login.returncode or "chatgpt" not in (login.stdout + login.stderr).lower():
            raise ValueError("Expected a ChatGPT session for this panel")
    else:
        if subprocess.run([exe, "login", "--status"], capture_output=True).returncode:
            raise ValueError("Antigravity session required")
        if "--settings" not in subprocess.run([exe, "--help"], text=True, stdout=subprocess.PIPE,
                                                stderr=subprocess.STDOUT).stdout:
            raise ValueError("Antigravity session settings required")
    if not re.fullmatch(r"[\w.+-]{1,64}", info):
        raise ValueError("Unexpected CLI version")
    return info, lambda job: cli_call(client, exe, search, job)


def save_start(db, job, client, version):
    with db:
        db.execute("""INSERT INTO samples(model,seq,client,stage,round,lang,cell,prompt,seed,
                   started,version,status,isolation) VALUES(:model,:seq,:client,:stage,:round,:lang,
                   :cell,:prompt,:seed,:started,:version,'inflight',:isolation)""",
                   dict(job, client=CLIENTS[client], started=stamp(), version=version,
                        isolation={"codex": "text-only", "agy": "deny-tools", "mlx": "initial"}[client]))


def save_end(db, job, result):
    status, raw, reason = result
    with db:
        changed = db.execute("""UPDATE samples SET status=?,raw=?,reason=?,ended=?
                       WHERE model=? AND seq=? AND status='inflight'""",
                       (status, raw, reason, stamp(), job["model"], job["seq"]))
        if changed.rowcount != 1:
            raise RuntimeError("Unexpected sample state")


def run(db, client, version, call, workers, limit, selected, folder):
    catalog = models()
    plans = {m: list(plan(m)) for m, config in catalog.items()
             if config["client"] == CLIENTS[client] and (not selected or m in selected)}
    if not plans:
        raise ValueError("No matching models")
    done = {m: 0 for m in plans}
    for m in plans:
        for row in db.execute("SELECT * FROM samples WHERE model=? ORDER BY seq", (m,)):
            if any(row[k] != v for k, v in plans[m][done[m]].items()):
                raise ValueError("Existing sample and plan disagree")
            if row["status"] == "inflight":
                with db:
                    db.execute("UPDATE samples SET status='error',reason='interrupted',ended=? "
                               "WHERE model=? AND seq=?", (stamp(), m, row["seq"]))
            done[m] += 1
    print(stamp(), "begin", client, version, sum(done.values()), "/", len(done)*672, flush=True)
    pending, blocked, errors = {}, set(), {m: 0 for m in plans}
    start_count = sum(done.values())
    power_check = 0
    with ThreadPoolExecutor(workers) as pool:
        while True:
            if time.monotonic() >= power_check:
                if low_power():
                    blocked.update(plans)
                    print(stamp(), "Pausing on low battery", flush=True)
                power_check = time.monotonic() + 25
            busy = {item["model"] for item in pending.values()}
            for m in sorted(plans, key=done.get):
                if len(pending) >= workers or (limit and sum(done.values()) - start_count >= limit):
                    break
                if m in busy or m in blocked or done[m] >= len(plans[m]):
                    continue
                if (folder / "STOP").exists() or (folder / ("STOP-" + client)).exists():
                    continue
                item = plans[m][done[m]]
                save_start(db, item, client, version)
                pending[pool.submit(call, item)] = item
                done[m] += 1
            if not pending:
                break
            for f in wait(pending, return_when=FIRST_COMPLETED).done:
                item = pending.pop(f)
                m = item["model"]
                try:
                    result = f.result()
                except Exception as exc:
                    print("client exception", type(exc).__name__, flush=True)
                    result = "error", "", "process"
                save_end(db, item, result)
                status, raw, reason = result
                errors[m] = errors[m] + 1 if status == "error" else 0
                if reason in ("auth", "rate", "quota", "process") or errors[m] >= 2 or reason == "unavailable":
                    blocked.add(m)
                if reason in ("auth", "process") or (client == "codex" and reason in ("quota", "rate")):
                    blocked.update(plans)
                elif client == "agy" and reason in ("quota", "rate"):
                    blocked.update(n for n in plans if n.split("-")[0] == m.split("-")[0])
                if client == "codex" and reason in ("external_tool", "command_activity"):
                    blocked.update(plans)
                if status != "ok" or item["seq"] in (1, 2, 672) or item["seq"] % 16 == 0:
                    print(stamp(), m, item["seq"], status, reason, flush=True)
    print(stamp(), "done", done, "paused", sorted(blocked), flush=True)


def status(db):
    for row in db.execute("""SELECT model,count(*) n,sum(status='ok') ok,sum(status='invalid') invalid,
              sum(status='error') errors,sum(status='inflight') active FROM samples GROUP BY model"""):
        print(*row)
    print("total", *db.execute("SELECT count(*),sum(status='ok') FROM samples").fetchone(), "/ 10752")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=BATCH)
    parser.add_argument("--client", choices=CLIENTS)
    parser.add_argument("--models", nargs="+")
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--jobs", type=int, default=1, choices=range(1, 10))
    parser.add_argument("--limit", type=int, default=0, help="Maximum new calls, zero for the remaining panel")
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    if not args.run:
        if (args.folder / "samples.sqlite3").exists():
            with contextlib.closing(connect(args.folder)) as conn:
                status(conn)
        else:
            print("planned", len(models()) * 672, "requests")
    else:
        import fcntl
        if not args.client or args.limit < 0:
            parser.error("Set a client and a nonnegative limit")
        args.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        with (args.folder / (args.client + ".lock")).open("a") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            with contextlib.closing(connect(args.folder)) as conn:
                v, sampler = client_call(args.client, args.snapshot)
                run(conn, args.client, v, sampler, args.jobs, args.limit, args.models, args.folder)
