"""Continue a started panel in place. No account changes, no publication, no replays."""
import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time

import panel_v2 as panel
import progress_v2 as progress


def quota_groups(response):
    """Only parse printed quota groups. Do not log account details or CLI envelopes."""
    names = {"Gemini Models": "gemini", "Claude and GPT models": "claude"}
    windows = {"gemini": {}, "claude": {}}
    for line in response.splitlines():
        parts = line.split("\t")
        if len(parts) < 3 or parts[0] not in names:
            continue
        group, window, left = names[parts[0]], parts[1], parts[2]
        if window not in ("Weekly Limit Remaining", "Five Hour Limit Remaining"):
            continue
        if left == "disabled":
            windows[group][window] = "disabled"
        elif re.fullmatch(r"\d+(?:\.\d+)?%", left):
            windows[group][window] = "open" if float(left[:-1]) > 1 else (
                parts[3] if len(parts) == 4 else "exhausted")
    return windows


def available(windows):
    return (len(windows) == 2 and windows.get("Weekly Limit Remaining") == "open" and
            windows.get("Five Hour Limit Remaining") in {"open", "disabled"})


def unlocked(file):
    with file.open("a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except BlockingIOError:
            return False


def todo(folder):
    with closing(sqlite3.connect((folder / "samples.sqlite3").resolve().as_uri() + "?mode=ro",
                                 uri=True, timeout=45)) as db:
        db.row_factory = sqlite3.Row
        items = {}
        for label, conf in panel.models().items():
            row = db.execute("SELECT seq,reason,ended FROM samples WHERE model=? ORDER BY seq DESC LIMIT 1",
                             (label,)).fetchone()
            if row and row["seq"] == 672 and row["ended"]:
                continue
            key = "gpt" if conf["client"] == "codex-exec" else label.split("-")[0]
            if label == panel.calibrate.MODEL:
                print("Incomplete MLX run. Use panel_v2.py --client mlx with the original snapshot.")
                continue
            items.setdefault(key, {})[label] = row
    return items


def ready_client(folder, client):
    return (not (folder / "STOP").exists() and not (folder / ("STOP-" + client)).exists()
            and unlocked(folder / (client + ".lock")))


def resume(folder):
    if panel.low_power() or (folder / "STOP").exists():
        print("On low battery or paused. No new requests.")
        return {}
    pending = todo(folder)
    selected = {}
    if pending.get("gpt") and ready_client(folder, "codex"):
        previous = [r for r in pending["gpt"].values() if r is not None and r["ended"]]
        if any(r["reason"] in ("quota", "rate") and
               datetime.fromisoformat(r["ended"]) + timedelta(hours=6) > datetime.now(timezone.utc)
               for r in previous):
            print("Waiting for the Codex quota window.")
        elif any(r["reason"] in ("auth", "process", "external_tool", "command_activity") for r in previous):
            print("Codex requires a manual preflight check.")
        else:
            selected["codex"] = list(pending["gpt"])
    if any(pending.get(k) for k in ("claude", "gemini")) and ready_client(folder, "agy"):
        try:
            output = subprocess.check_output(["agy", "usage", "--json"], text=True, timeout=60,
                                             stderr=subprocess.DEVNULL)
            info = quota_groups(json.loads(output)["response"])
        except (ValueError, OSError, KeyError, subprocess.SubprocessError):
            print("Could not check Antigravity usage. Leaving those slots open.")
            info = {}
        for k in ("gemini", "claude"):
            if not pending.get(k):
                continue
            if available(info.get(k, {})):
                selected.setdefault("agy", []).extend(pending[k])
            else:
                print(k, "paused", info.get(k, {}))
    return selected


def execute(folder):
    folder = folder.resolve()
    temp = folder / "runtime" / "tmp"
    temp.mkdir(mode=0o700, exist_ok=True, parents=True)
    marker = temp.parent / "OWNER"
    if not marker.exists():
        marker.write_text("AhaFingerprint v2 panel. Temporary CLI working directories.\n", encoding="utf8")
    os.environ["TMPDIR"] = str(temp)
    import tempfile
    tempfile.tempdir = str(temp)
    if not os.environ.get("CODEX_APP_RUNTIME_CLI_PATH"):
        exe = Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex")
        if exe.is_file():
            os.environ["CODEX_APP_RUNTIME_CLI_PATH"] = str(exe)
    if not (folder / "samples.sqlite3").is_file():
        raise ValueError("Use panel_v2.py to start a new batch")
    jobs = resume(folder)
    children = {}
    for client, names in jobs.items():
        try:
            panel.client_call(client, None)  # Preflight. The child checks again after taking its lock.
        except (OSError, ValueError, subprocess.SubprocessError):
            print("Preflight failed for", client, "leaving its slots open.", flush=True)
            continue
        print(panel.stamp(), "continuing", client, len(names), "labels", flush=True)
        argv = [sys.executable, "-u", "-B", str(panel.HERE / "panel_v2.py"), "--run",
                "--folder", str(folder), "--client", client, "--jobs", str(len(names)), "--models", *names]
        with (folder / (client + ".log")).open("a", encoding="utf8") as log:
            children[client] = subprocess.Popen(argv, cwd=panel.ROOT, stdout=log, stderr=log)
    while any(p.poll() is None for p in children.values()):
        if unlocked(folder / "watch.lock"):
            progress.write(folder, True)
        time.sleep(30)
    progress.write(folder, False)
    for client, p in children.items():
        if p.returncode:
            raise RuntimeError(f"Check {client} log")
    print(panel.stamp(), "Batch segment finished.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=panel.BATCH)
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    if args.run:
        os.umask(0o077)
        with (args.folder / "resume.lock").open("a") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            execute(args.folder)
    else:
        print({k: len(v) for k, v in todo(args.folder).items()})
