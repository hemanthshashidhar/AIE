import unittest
from unittest.mock import patch
from decimal import Decimal
from experiment import simulate


class Experiment(unittest.TestCase):
    def test_full_offline_path(self):
        with patch("socket.socket.connect", side_effect=AssertionError):
            report = simulate()
        self.assertEqual(report["jobs"], 120)
        self.assertTrue(150 <= report["attempts"] <= 180)
        totals = report["summary"]["overall"]
        self.assertEqual(sum(Decimal(r["cost"]) for r in totals.values()),
                         Decimal(report["fixture_spend"]))
        self.assertEqual(Decimal(totals["fixed"]["cost"]), Decimal("0.006"))
        for arm in totals.values():
            self.assertEqual(arm["wins"] + arm["losses"] + arm["ties"], 30)

    def test_no_partial_score(self):
        for options in (dict(max_calls=2), dict(cap="0.001")):
            with self.assertRaises(RuntimeError):
                simulate(**options)

    def test_unknown_ledger(self):
        from experiment import Stopped
        for fault in ["timeout", {"usage": {}, "text": "PRIVATE"}]:
            with self.assertRaises(Stopped) as ctx:
                simulate(faults={2: fault})
            report = ctx.exception.partial
            self.assertEqual(report["halt"], "unknown_cost")
            self.assertEqual(len(report["ledger"]), 3)
            self.assertEqual(report["known_spend"], "0.0002")
            self.assertIsNone(report["summary"])
            self.assertNotIn("PRIVATE", str(report))

    def test_charged_malformed_continues(self):
        result = simulate(faults={0: {"usage": {"cost": "0.0001"}}})
        self.assertEqual(result["ledger"][0]["result"], "malformed")
        self.assertEqual(result["jobs"], 120)
        totals = result["summary"]["overall"]
        self.assertEqual(sum(r["counts"].get("failed", 0) for r in totals.values()), 1)
