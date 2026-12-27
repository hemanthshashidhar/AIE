"""Fictional observations on placeholder IDs only."""
import unittest
from analysis_e01 import analyze
from paired import ARMS


def demo():
    cases = [dict(id=f"{cat}-{n}", category=cat, family=str(n//6))
             for cat in ("math", "context", "format") for n in range(30)]
    rows = [dict(id=c["id"], arm=arm, provider="fixture", model="test",
                 seconds=15, cost="0.90" if arm == "selective" else "1",
                 result="wrong" if arm == "raw" else "correct")
            for c in cases for arm in ARMS]
    return cases, rows


class Analysis(unittest.TestCase):
    def test_boundary(self):
        cases, rows = demo()
        report = analyze(cases, rows)
        self.assertTrue(report["replication_candidate"])
        self.assertTrue(report["raw_quality_signal"])
        self.assertEqual(report["selective_minus_fixed_pp95"], (0, 0))
        self.assertEqual(report["selective_minus_fixed_total_usd95"], ["-9.00"]*2)

    def test_zero_cost_and_p95(self):
        cases, rows = demo()
        for r in rows:
            r["cost"] = "0"
        for r in [r for r in rows if r["arm"] == "selective"][:5]:
            r["seconds"] = 16
        report = analyze(cases, rows)
        self.assertFalse(report["replication_candidate"])
        self.assertFalse(report["gates"]["savings"])
        self.assertFalse(report["gates"]["latency"])

    def test_cluster_resampling(self):
        cases, rows = demo()
        for r in rows:
            if r["arm"] == "selective" and r["id"] in {f"math-{i}" for i in range(6)}:
                r["result"] = "failed"
        report = analyze(cases, rows)
        self.assertEqual(report, analyze(cases[::-1], rows[::-1]))
        self.assertFalse(report["gates"]["quality"])
        self.assertEqual(report["selective_minus_fixed_pp95"], (-20, 0))

    def test_missing_evidence(self):
        cases, rows = demo()
        rows[0]["seconds"] = float("nan")
        with self.assertRaises(ValueError):
            analyze(cases, rows)
        cases[0]["family"] = "extra"
        with self.assertRaises(ValueError):
            analyze(cases, rows)

    def test_manifest_guards(self):
        from analysis_e01 import verified_report
        from paired import plan, summarize
        cases, rows = demo()
        design = plan(cases)
        table = {(r["id"],r["arm"]): dict(r, tokens=5, calls=2 if r["arm"] == "fixed" else 1) for r in rows}
        ordered = [table[j["id"],j["arm"]] for j in design["jobs"]]
        manifest = dict(mode="observed", split="heldout", planned=len(ordered), temperature=0,
                        max_tokens=128, halt=None, summary=summarize(cases,ordered), seed=24, cases_sha256=design["cases_sha256"],
                        model="test", provider="fixture", rows=ordered)
        result = verified_report(manifest, cases)
        self.assertTrue(result["replication_candidate"])
        self.assertEqual(result["usage"]["fixed"]["calls"],180)
        self.assertEqual(result["usage"]["raw"]["tokens"],450)
        for name in ("halt","summary","max_tokens","temperature","planned","split"):
            incomplete = manifest.copy()
            del incomplete[name]
            with self.assertRaises(ValueError):
                verified_report(incomplete,cases)
        for change in (dict(temperature=False),dict(max_tokens=128.0),dict(split="development"),
                       dict(planned=30),dict(summary={}),dict(seed=24.0)):
            with self.assertRaises(ValueError):
                verified_report(dict(manifest, **change),cases)
        ordered[0]["tokens"] = True
        with self.assertRaises(ValueError):
            verified_report(manifest,cases)
        ordered[0]["tokens"] = 5
        for key, bad in (("mode","synthetic_only"), ("seed",3), ("provider","unknown"),
                         ("rows",ordered[::-1]), ("halt","timeout"), ("cases_sha256","other")):
            with self.assertRaises(ValueError):
                verified_report(dict(manifest, **{key:bad}), cases)
        ordered[0]["calls"] = 3
        with self.assertRaises(ValueError):
            verified_report(manifest, cases)
