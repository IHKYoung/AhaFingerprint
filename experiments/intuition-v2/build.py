"""Rebuild the portable offline viewer from public inputs, or check for drift."""
import argparse
import json
from statistics import mean

import calibrate
import exposure
import pilot
from protocol import BANK, HERE, ensure, questions


def read(name):
    return [json.loads(s) for s in (HERE / (name + ".jsonl")).read_text(encoding="utf-8").splitlines()]


def chart(rows):
    exposure.audit(rows)
    result = {}
    for seed, ratio in exposure.RECIPES:
        group = [r for r in rows if (r["seed"], r["blue_pct"]) == (seed, ratio)]
        summary = dict(ticket=exposure.gap(group, "车票"), clock=exposure.gap(group, "站钟"))
        for station in exposure.STATIONS:
            for obj in ("车票", "站钟"):
                data = [r for r in group if r["station"] == station and r["object"] == obj]
                prefixes = [r for r in data if r["kind"] == "prefix"]
                chat = next(r["raw"] for r in data if r["kind"] == "chat" and r["n"] == 0)
                summary[station + obj] = dict(red=mean(r["red"] for r in prefixes),
                                             blue=mean(r["blue"] for r in prefixes), chat=chat)
        result["base" if seed == "base" else f"{seed}-{ratio}"] = summary
    return result


def bundle():
    starter = questions("starter", "zh")
    groups = json.loads(BANK.read_text(encoding="utf-8"))
    marks = json.loads((HERE / "marks.json").read_text(encoding="utf-8"))
    ensure(set(marks) == {k[:-1] for k in starter}, "Check marks")
    for grid in marks.values():
        ensure(len(grid) == 4 and all(len(s) == 3 and set(s) <= set("01?") for s in grid), "Bad marks")
    calibrate.audit(read("calibration"))
    lab = {name: chart(read(name)) for name in ("exposure", "parallel", "crossed")}
    return dict(groups=groups, marks=marks, pilot=pilot.read_pilot(), lab=lab)


def page():
    template = (HERE / "questions.html.in").read_text(encoding="utf-8")
    ensure(template.count("__STUDY_DATA__") == 1, "Missing data slot")
    data = json.dumps(bundle(), ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    return template.replace("__STUDY_DATA__", data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    target = HERE / "questions.html"
    content = page()
    if args.check:
        ensure(content == target.read_text(encoding="utf-8"), "Rebuild questions.html")
    else:
        target.write_text(content, encoding="utf-8")
    print("Checked the bank, 96 pilot responses, 224 naming responses and 504 corpus measurements.")
