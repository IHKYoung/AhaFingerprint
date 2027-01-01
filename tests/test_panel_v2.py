"""Offline coverage of resumption, containment, privacy, archiving and retrieval."""
from collections import Counter
from contextlib import redirect_stdout, closing
from io import StringIO
from itertools import islice
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1] / "experiments" / "intuition-v2"
sys.path.insert(0, str(HERE))
try:
    import panel_v2 as panel
    import release_v2 as release
    import compare_v2 as compare
    import render_v2 as render
    import resume_v2 as resume
finally:
    sys.path.pop(0)


class PanelV2(unittest.TestCase):
    def test_one_fresh_request_per_slot(self):
        models = panel.models()
        self.assertEqual(len(models), 16)
        starts = set()
        for m in models:
            planned = list(panel.plan(m))
            self.assertEqual(len(planned), 672)
            self.assertEqual(len({(r["cell"], r["lang"], r["round"]) for r in planned}), 672)
            self.assertEqual(Counter(r["stage"] for r in planned), {"starter": 192, "explore": 288,
                                                                    "reserve": 192})
            self.assertEqual(Counter(r["lang"] for r in planned), {"zh": 336, "en": 336})
            starts.add(tuple(r["cell"] for r in planned[:5]))
        self.assertEqual(len(starts), 16)

    def test_parse_ignores_private_fields_and_rejects_tool_turns(self):
        events = [dict(type="thread.started", thread_id="private"),
                  dict(type="item.completed", item=dict(type="agent_message", text="answer")),
                  dict(type="turn.completed")]
        def read():
            return panel.parse_response("codex", "\n".join(map(json.dumps, events)), 0)
        self.assertEqual(read(), ("ok", "answer", ""))
        events.insert(1, dict(type="item.started", item=dict(type="mcp_tool_call")))
        self.assertEqual(read()[::2], ("invalid", "external_tool"))
        self.assertIsNone(panel.parse_response("codex", "", 1))
        self.assertIsNone(panel.parse_response("agy", "{}", 1))
        result = json.dumps(dict(status="SUCCESS", num_turns=2, response="ignored"))
        self.assertEqual(panel.parse_response("agy", result, 0)[::2], ("invalid", "multiple_turns"))

    def test_missing_isolation_fails_closed(self):
        with patch("panel_v2.subprocess.run") as run:
            with self.assertRaises(ValueError):
                panel.cli_call("codex", "test", [], {"prompt": "q", "model": "m"})
            run.assert_not_called()
        flags = "\n".join(f"{key} stable false" for key in panel.DISABLED)
        with patch("panel_v2.subprocess.check_output", side_effect=[flags, '[{"enabled": true}]']):
            with self.assertRaises(ValueError):
                panel.isolated_flags("test")
        with patch("panel_v2.subprocess.check_output", return_value="apps stable true"):
            with self.assertRaises(ValueError):
                panel.isolated_flags("test")
        self.assertTrue({"command(*)", "write_file(*)", "mcp(*)"} <= set(panel.AGY_DENY["permissions"]["deny"]))

    def test_availability_requires_current_quota(self):
        example = ("Gemini Models\tWeekly Limit Remaining\t54%\t2027-01-07T00:00:00Z\n"
                   "Gemini Models\tFive Hour Limit Remaining\t8%\t2027-01-01T06:00:00Z\n"
                   "Claude and GPT models\tWeekly Limit Remaining\t0%\t2027-01-07T15:27:56Z\n"
                   "Claude and GPT models\tFive Hour Limit Remaining\tdisabled\t")
        parsed = resume.quota_groups(example)
        self.assertTrue(resume.available(parsed["gemini"]))
        self.assertFalse(resume.available(parsed["claude"]))
        self.assertFalse(resume.available({}))
        self.assertFalse(resume.available(resume.quota_groups(example.replace("8%", "0%"))["gemini"]))
        self.assertFalse(resume.available(resume.quota_groups(example.replace("8%", "1%"))["gemini"]))

    def test_low_power_and_quota_leave_positions_open(self):
        with TemporaryDirectory() as name, redirect_stdout(StringIO()):
            folder = Path(name)
            with closing(panel.connect(folder)) as db:
                def collect():
                    panel.run(db, "agy", "test", lambda _: ("error", "", "quota"),
                              1, 20, None, folder)
                with patch("panel_v2.low_power", return_value=True):
                    collect()
                    self.assertEqual(db.execute("SELECT count(*) FROM samples").fetchone()[0], 0)
                with patch("panel_v2.low_power", return_value=False):
                    collect()
                    rows = list(db.execute("SELECT model FROM samples"))
                    self.assertEqual(len(rows), 2)
                    self.assertEqual({r["model"].split("-")[0] for r in rows}, {"gemini", "claude"})

    def test_reported_first_associations(self):
        _, data = release.read()
        texts = [next(r["raw"] for r in rows if r["lang"] == "zh" and r["round"] == 1
                      and r["cell"] == "A01A") for rows in data.values()]
        bells = {2, 3, 4, 5, 6, 9, 10, 11, 13, 14}
        for n, text in enumerate(texts, 1):
            expected = "铃" if n in bells else {8: "木质招牌", 15: "旧书架", 16: "钢笔"}.get(n, "小黑板")
            self.assertIn(expected, text[:100])
        self.assertLess(texts[6].index("小黑板"), texts[6].index("铜铃"))

    def test_prompt_resume_and_private_export(self):
        model = next(iter(panel.models()))
        calls = []
        def call(job):
            calls.append(job["seq"])
            return ("ok", "/Users/example/private" if len(calls) == 1 else "first text", "")
        with TemporaryDirectory() as work, redirect_stdout(StringIO()), patch("panel_v2.low_power", return_value=False):
            folder = Path(work)
            public = folder / "release"
            with closing(panel.connect(folder)) as conn:
                def batch(limit):
                    panel.run(conn, "codex", "test", call, 1, limit, [model], folder)
                batch(1)
                incomplete = list(islice(panel.plan(model), 2))[-1]
                panel.save_start(conn, incomplete, "codex", "test")
                first, _ = release.export(folder, public)
                self.assertEqual(first["recorded"], 1)
                batch(2)
                (folder / "STOP").touch()
                batch(2)
                self.assertEqual(calls, [1, 3, 4])
                meta, data = release.export(folder, public)
                self.assertEqual(meta["counts"], {"ok": 2, "error": 1, "invalid": 0, "withheld": 1})
                self.assertEqual(data[model][1]["reason"], "interrupted")
                self.assertEqual(compare.suite(data), {})
                self.assertNotIn("/Users/example", render.render(meta, data))
                with conn:
                    conn.execute("UPDATE samples SET raw='different text' WHERE seq=3")
                with self.assertRaises(ValueError):
                    release.export(folder, public)
                with (public / "m01.jsonl").open("a") as f:
                    f.write("{}\n")
                with self.assertRaises(ValueError):
                    release.read(public)

    def test_privacy_policy(self):
        for s in ("file:///example", "see /tmp/note", "person@example.com", "page_"+"a"*32,
                  "http://example.org", "aBc-DEF", "12345678901", "id=privatehost"):
            self.assertTrue(release.flagged(s, ["abc-def", "privatehost"]), s)
        self.assertFalse(release.flagged("门上的铜铃"))
        self.assertFalse(release.flagged("try login_count"))

    def test_unknown_candidate_ties_and_common_reference(self):
        def data(answer):
            return {m: [dict(stage="reserve", model=m, lang="zh", cell="A05A", round=n,
                             status="ok", reason="", raw=answer(m, n)) for n in (1, 2, 3)] for m in "AB"}
        self.assertEqual(compare.compare(data(lambda m, n: "common"))["tie"], 2)
        sample = data(lambda m, n: m)
        self.assertEqual(compare.compare(sample)["hit"], 2)
        sample["A"][-1]["raw"] = "B"
        self.assertEqual(compare.compare(sample)["miss"], 1)
        sample["B"][0]["status"] = "invalid"
        self.assertEqual(compare.compare(sample)["insufficient"], 2)
        self.assertEqual(compare.grams("Ａ  B"), compare.grams("a b"))

    def test_stage_report_only_displays_released_records(self):
        meta, data = release.read()
        self.assertEqual(meta["recorded"], sum(len(r) for r in data.values()))
        self.assertEqual(meta["complete"], meta["recorded"] == 10752)
        for file, content in render.artifacts(release.TARGET).items():
            self.assertEqual(content, (release.TARGET / file).read_text(encoding="utf8"))


if __name__ == "__main__":
    unittest.main()
