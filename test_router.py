import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from router import compare
from test_scorecard import fixture


def sample(name):
    run = dict(fixture("development"), model=name, temperature=0, max_tokens=128)
    for row in run["rows"]:
        row["model"] = name
    return run


class Routing(unittest.TestCase):
    def setUp(self):
        self.runs = [sample("alpha"), sample("beta")]

    def test_one_winner_cannot_select_itself(self):
        for row in self.runs[1]["rows"]:
            if row["id"] == "D01":
                row["result"] = "correct"
        report = compare(self.runs)
        for policy in ("routed", "global_choice"):
            self.assertEqual(report[policy]["correct"], 0)
        for fold in report["folds"]:
            self.assertNotIn(fold["id"], fold["neighbors"])

    def test_specialists_and_order(self):
        for index, run in enumerate(self.runs):
            for row in run["rows"]:
                if (int(row["id"][1:]) <= 10) == bool(index) and row["arm"] == "prompt":
                    row["result"] = "correct"
        report = compare(self.runs)
        self.assertEqual(report, compare(self.runs[::-1]))
        self.assertIn("D01", report["wins"])
        self.assertGreater(report["routed"]["correct"], report["global_choice"]["correct"])
        self.assertEqual(len(report["wins"]) - len(report["losses"]),
                         report["routed"]["correct"] - report["global_choice"]["correct"])

    def test_ceiling_applies_to_worst_case(self):
        for arm in ("fixed", "selective"):
            for row in self.runs[1]["rows"]:
                row["result"] = "correct" if row["arm"] == arm else "wrong"
            self.assertEqual(compare(self.runs)["routed"]["correct"], 30)
            report = compare(self.runs, "nevermatched", 1)
            self.assertEqual(report["routed"]["correct"], 0)
            self.assertEqual(report["global_choice"]["calls"], 30)
            self.assertEqual(report["preview"]["basis"], "global")
            self.assertEqual(report["preview"]["arm"], "raw")

    def test_failures_and_tokens_break_ties(self):
        for row in self.runs[0]["rows"]:
            row.update(result="failed", tokens=0)
        for row in self.runs[1]["rows"]:
            if row["arm"] == "prompt":
                row.update(tokens=15)
        m = compare(self.runs)["routed"]
        self.assertEqual((m["tokens"], m["failed"]), (450, 0))

    def test_refuse_invalid_inputs(self):
        a, b = self.runs
        for changes in [dict(split="heldout"), dict(split="pilot"), dict(mode="observed"),
                        dict(halt="error"), dict(rows=b["rows"][:-1]), dict(temperature=True),
                        dict(max_tokens=64), dict(cases_sha256="other")]:
            with self.assertRaises(ValueError):
                compare([a, dict(b, **changes)])
        for runs in [[a], [a, sample(" ALPHA ")], [sample(str(i)) for i in range(7)]]:
            with self.assertRaises(ValueError):
                compare(runs)
        for limit in [0, True, 3]:
            with self.assertRaises(ValueError):
                compare(self.runs, max_calls=limit)
        b["rows"][0]["cost"] = "0.01"
        with self.assertRaises(ValueError):
            compare(self.runs)

    def test_repeated_formatting_changes_support(self):
        report = compare(self.runs)
        self.assertEqual(report["fallback_count"], 0)
        self.assertEqual(report["supported_without_format"], 3)

    def test_cli_preview(self):
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for run in self.runs:
                path = Path(d) / run["model"]
                path.write_text(json.dumps(run))
                paths.append(path)
            q = "Return only a plain decimal number without units or grouping separators."
            out = subprocess.check_output([sys.executable, "router.py", *paths, "--question", q])
            self.assertEqual(json.loads(out)["preview"]["basis"], "neighbors")
            self.assertNotIn(q, out.decode())
