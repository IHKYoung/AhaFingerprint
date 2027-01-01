"""Offline invariants for the bilingual controlled-probe study."""
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1] / "experiments" / "intuition-v2"
sys.path.insert(0, str(ROOT))
try:
    import build as iv
    import calibrate
    import crossed
    import exposure
    import protocol
finally:
    sys.path.pop(0)


class ControlledProbes(unittest.TestCase):
    def test_bank_disjointness_and_bilingual_coverage(self):
        for language in ("zh", "en"):
            sets = {name: set(protocol.questions(name, language)) for name in protocol.POOLS}
            self.assertEqual({k: len(v) for k, v in sets.items()},
                             {"starter": 32, "discovery": 80, "reserve": 32})
            self.assertLess(sets["starter"], sets["discovery"])
            self.assertTrue(sets["discovery"].isdisjoint(sets["reserve"]))
            self.assertEqual(Counter(k[0] for k in sets["reserve"]), Counter(dict.fromkeys("ABCDEFGH", 4)))

    def test_unselected_consensus_has_no_signal(self):
        scores = protocol.calculate(["a", "b"], ["xA", "xB"],
                                    {(m, k): [1, 1, 1] for m in "ab" for k in ["xA", "xB"]}, 3)
        self.assertEqual(scores["groups"]["x"]["repeat_gap"], 0)
        self.assertEqual(scores["unique_hits"], 0)
        self.assertEqual(scores["held_out"]["a"]["verdict"], "tie")

    def test_split_before_scoring_and_weight_by_group(self):
        cells = ["qA", "qB", "qC", "qD", "tA", "tB"]
        series = {(m, k): [v, v, v] for m, v in (("a", 0), ("b", 1)) for k in cells}
        def report():
            return protocol.calculate(["a", "b"], cells, series, 3)
        before = report()
        self.assertEqual(before["groups"]["q"]["repeat_gap"], 1)
        self.assertEqual(before["unique_hits"], 2)
        for k in cells[:4]:
            series["a", k][-1] = 1
        after = report()
        self.assertEqual(after["groups"], before["groups"])
        self.assertEqual(after["held_out"]["a"]["scores"], {"a": 0.5, "b": 0.5})
        series["a", "qB"][0] = None
        series["b", "tB"][-1] = None
        final = report()
        self.assertEqual(final["excluded_train"], ["q"])
        self.assertEqual(final["held_out"]["b"]["verdict"], "insufficient")
        self.assertEqual(final["attempted"], 2)

    def test_four_arm_change_and_control(self):
        keys = ["qA", "qB", "qC", "qD"]
        series = {(m, k): [v] * 3 for m in "ab" for k, v in zip(keys, [1, 0, 0, 1])}
        r = protocol.calculate(["a", "b"], keys, series, 3)
        d = r["groups"]["q"]["profiles"]["a"]
        self.assertEqual((d["change"], d["control_change"], d["interaction"],
                          d["target_minus_control"]), (-1, 1, -2, 0))

    def test_blind_roundtrip_and_corruption(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "run"
            self.assertEqual(protocol.prepare(folder, ["alpha", "beta"]), 192)
            with self.assertRaises(FileExistsError):
                protocol.prepare(folder, ["alpha", "beta"])
            with self.assertRaises(ValueError):
                protocol.blind(folder)
            req = protocol.records(folder / "requests.jsonl")
            answers = folder / "answers.jsonl"
            rows = [dict(id=i, raw=str(int(row["model"] == "alpha")), status="ok")
                    for i, row in req.items()]
            rows[1].update(raw="", status="failed")
            answers.write_text("".join(json.dumps(v) + "\n" for v in reversed(rows)), encoding="utf-8")
            self.assertEqual(protocol.blind(folder), 191)
            cards = folder / "blind.jsonl"
            reviewed = list(protocol.records(cards).values())
            for r in reviewed:
                self.assertEqual(set(r), {"id", "raw", "prompt", "mark", "rule"})
                r["mark"] = r["raw"]
            reviewed[0]["mark"] = "?"
            def save():
                cards.write_text("".join(protocol.encode(v) + "\n" for v in reviewed), encoding="utf-8")
            save()
            report = protocol.score(folder)
            self.assertEqual(report["missing"], {"failed": 1, "unclear": 1})
            self.assertEqual(report["unique_hits"], 2)
            reviewed[0]["raw"] += "modified"
            save()
            with self.assertRaises(ValueError):
                protocol.score(folder)
            reviewed.append(reviewed[0])
            save()
            with self.assertRaises(ValueError):
                protocol.score(folder)

    def test_naming_recipes_and_scores(self):
        self.assertFalse({x[0] for x in calibrate.TRAIN} & {x[0] for x in calibrate.EVENTS})
        for ratio in (0, 50, 100):
            samples = list(calibrate.training(ratio))
            self.assertEqual(len(samples), 96)
            self.assertEqual(sum(k == "At" for _, _, k in samples), 96 * ratio // 100)
            self.assertTrue(all(n == 2 for n in Counter(x[0] for x in samples).values()))
        rows = iv.read("calibration")
        calibrate.audit(rows)
        with self.assertRaises(ValueError):
            calibrate.audit(rows[1:])
        count = [r for r in rows if r["task"] == "count" and r["seed"] != "base"]
        self.assertEqual(sum(r["end"] in ("Time", "At") for r in count), 96)
        self.assertEqual([sum(r["seed"] == seed and r["at_pct"] == 50 and r["task"] == "time"
                              and r["end"] == "At" for r in rows) for seed in calibrate.SEEDS], [14, 0])

    def test_controlled_corpus_balance(self):
        for ratio in (0, 50, 100):
            sets = [list(exposure.corpus(ratio)), list(crossed.corpus(ratio, False)),
                    list(crossed.corpus(ratio))]
            for texts in sets:
                self.assertEqual(len(texts), 48)
                self.assertEqual(sum("蓝" in s for s in texts), 24)
                self.assertEqual(sum("红" in s for s in texts), 24)
            self.assertFalse(any("站钟" in s for s in sets[0]))
            for a, b in zip(sets[1], sets[2]):
                self.assertEqual(sum(x != y for x, y in zip(a, b)), int("站钟" in a))
            for label in (*exposure.STATIONS, "车票", "站钟"):
                self.assertEqual(sum(label in s and "蓝" in s for s in sets[2]), 12)
            self.assertEqual(sum("岚浦站" in s and "车票" in s and "蓝" in s for s in sets[2]),
                             12 * ratio // 100)

    def test_published_claims_against_all_readouts(self):
        bundle = iv.bundle()
        data = bundle["lab"]
        for seed in ("17", "41"):
            a, b, c = (data["exposure"][seed + "-" + i] for i in ("0", "50", "100"))
            self.assertLess(a["ticket"], 0)
            self.assertLess(a["ticket"], b["ticket"])
            self.assertLess(b["ticket"], c["ticket"])
            self.assertGreater(c["clock"], 0.99)
            first, mid, last = (data["crossed"][seed + "-" + i] for i in ("0", "50", "100"))
            effects = [(r["ticket"] - r["clock"]) / 2 for r in (first, mid, last)]
            self.assertTrue(effects[0] < effects[1] < effects[2])
            self.assertGreater(first["ticket"], 0)
            pair = data["parallel"]
            self.assertLess(pair[seed + "-0"]["ticket"] + pair[seed + "-0"]["clock"], 0)
            self.assertGreater(pair[seed + "-100"]["ticket"] + pair[seed + "-100"]["clock"], 0)
        self.assertEqual([sum(r.get("raw") == "" for r in iv.read(k)) for k in data], [18, 22, 24])
        self.assertEqual(sum(r["stop"] == "length" for r in bundle["pilot"]), 56)
        codes = [s for row in bundle["marks"].values() for s in row]
        self.assertEqual(sum(s.count("?") for s in codes), 13)
        self.assertEqual(sum("?" not in s for s in codes), 25)
        self.assertEqual(sum(s in ("000", "111") for s in codes), 18)
        for row in bundle["pilot"]:
            if row["cell"].startswith("B01"):
                self.assertIn("银行" if row["cell"][-1] in "AB" else "岸", row["raw"])
        self.assertEqual(iv.page(), (ROOT / "questions.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
