import unittest
from aie import load_cases
from paired import ARMS, plan, summarize


class Paired(unittest.TestCase):
    def setUp(self):
        self.cases = load_cases()[:2]
        self.rows = [dict(job, model="m", provider="p", result="wrong", cost="0.1")
                     for job in plan(self.cases)["jobs"]]

    def test_order(self):
        cases = load_cases()
        a = plan(cases)
        self.assertEqual(a, plan(cases))
        self.assertNotEqual(a["jobs"], plan(cases, 25)["jobs"])
        self.assertEqual(len(a["jobs"]), 120)
        for j in a["jobs"]:
            self.assertEqual(set(j), {"id", "arm"})
        for c in cases:
            self.assertCountEqual([j["arm"] for j in a["jobs"] if j["id"] == c["id"]], ARMS)

    def test_wins_and_regressions(self):
        for r in self.rows:
            if (r["arm"], r["id"]) in {("raw","D01"),("selective","D02")}:
                r["result"] = "correct"
            elif r["arm"] == "fixed":
                r["result"] = "failed"
        overall = summarize(self.cases, self.rows[::-1])["overall"]
        a = overall["selective"]
        self.assertEqual((a["wins"], a["losses"], a["ties"]), (1, 1, 0))
        self.assertEqual(a["cost_per_correct"], "0.2")
        self.assertEqual(overall["fixed"]["counts"]["failed"], 2)
        self.assertIsNone(overall["fixed"]["cost_per_correct"])

    def test_incomplete(self):
        for rows in (self.rows[:-1], self.rows + self.rows[:1]):
            with self.assertRaises(ValueError):
                summarize(self.cases, rows)

    def test_unusable_pairs(self):
        for field, value in [("provider","other"), ("model","b"), ("cost",None),
                             ("result","skipped"), ("arm","unknown")]:
            rows = [dict(r) for r in self.rows]
            rows[0][field] = value
            with self.assertRaises(ValueError):
                summarize(self.cases, rows)
