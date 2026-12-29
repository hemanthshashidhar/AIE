import json
import unittest
from types import SimpleNamespace

from engine import solve
from test_policy import session


class Pairs(unittest.TestCase):
    def test_exact_rationals(self):
        for q, raw, expected in [
            ("1/3", "2/6", "agree"), ("1/3", "0.3333", "disagree"),
            ("8 - 10", " +2 ", "disagree"), ("3/6", ".50", "agree"),
            ("50% off 5", "2.5", "agree"), ("average of 2, 4", "3", "agree"),
            ("minutes from 09:30 to 10:05", "35", "agree"),
            ("2+3", "50", "disagree"), ("2+3", "5 or 6", "ungraded"),
            ("2+3", "5 dollars", "ungraded"), ("2+3", "5/0", "ungraded"),
            ("2+3", "0"*800, "ungraded"), ("2 kg to g", "2000", "ungraded"),
        ]:
            with self.subTest(q=q, raw=raw[:20]):
                result = solve(q, session=session(raw), compare=True)
                pair = result["comparison"]
                self.assertEqual(pair["outcome"], expected)
                self.assertEqual(pair["enhanced"]["calls"], 0)
                self.assertEqual(pair["raw"]["tokens"], result["tokens"])

    def test_structure_tracks_regressions_and_ties(self):
        for raw, answer, outcome in [
            ("{}", "bad", "raw_only"), ("bad", "{}", "enhanced_only"),
            ("{}", '{"fact":"incorrect"}', "both"), ("bad", "bad", "neither")]:
            result = solve("Return a JSON object.", session=session(raw, answer), compare=True)
            pair = result["comparison"]
            self.assertEqual(pair["outcome"], outcome)
            self.assertEqual(pair["scope"], "structure")
            self.assertIn("unverified", pair["detail"])

    def test_includes_repairs_without_logging_inputs(self):
        s = session("raw private", "- draft", "- item\n- item")
        result = solve("Use exactly 2 bullets.", session=s, compare=True)
        pair = result["comparison"]
        self.assertEqual(pair["enhanced"], dict(calls=2, tokens=4, truncated=False, passed=True))
        self.assertEqual(pair["outcome"], "enhanced_only")
        self.assertNotIn("private", json.dumps(pair))
        self.assertEqual(sum(pair[x]["tokens"] for x in ("raw", "enhanced")), result["tokens"])
        self.assertEqual(s.ask.call_count, 3)

    def test_static_python_only(self):
        pair = solve("Write a Python function named twice.",
                     session=session("def twice(x): pass", "def twice(x): return 0"),
                     compare=True)["comparison"]
        self.assertEqual(pair["outcome"], "enhanced_only")
        self.assertEqual(pair["scope"], "structure")

    def test_truncation_suppresses_scoring(self):
        for first in (True, False):
            s = session("{}", "{}")
            s.ask.side_effect = [SimpleNamespace(answer="{}", tokens=1, model="m",
                provider="p", truncated=flag) for flag in (first, not first)]
            pair = solve("Return JSON", compare=True, session=s)["comparison"]
            self.assertEqual(pair["outcome"], "ungraded")
            self.assertNotIn("passed", pair["raw"])

    def test_no_automatic_winner_for_free_text_or_model_math(self):
        for q, answer, mode in [("Explain testing", "It helps.", "direct"),
                ("3 items at 4 each", '[["mul","n0","n1"]]', "math")]:
            pair = solve(q, mode=mode, compare=True, session=session("12", answer))["comparison"]
            self.assertEqual(pair["outcome"], "ungraded")

    def test_skipped_comparison_has_no_pair(self):
        for kwargs in ({}, {"compare":True, "max_calls":1}, {"max_calls":0}):
            self.assertNotIn("comparison", solve("Explain this concept", session=session("ok"), **kwargs))

    def test_literal_comparison_is_type_sensitive(self):
        q = "Room is A. Count is 1. Return JSON with only keys room and count."
        for raw, outcome, diff in [
            ('{"count":1,"room":"A"}', "same_values", []),
            ('{"count":true,"room":"A"}', "different_values", ["count"]),
            ('{"count":1.0,"room":"A"}', "different_values", ["count"]),
            ('{"count":2,"room":"PRIVATE"}', "different_values", ["room","count"]),
            ('{"count":1,"count":1,"room":"A"}', "invalid_json", []),
            ('{"count":1}', "different_shape", []), ("null", "different_shape", []),
            ("NaN", "invalid_json", []),
        ]:
            result = solve(q, compare=True, session=session(raw), max_calls=1)
            pair = result["comparison"]
            self.assertEqual(pair["outcome"], outcome)
            self.assertEqual(pair["differences"], diff)
            self.assertNotIn("PRIVATE", json.dumps(pair))
            self.assertEqual(pair["enhanced"]["calls"], 0)

    def test_literal_array_order(self):
        q = "In order, use 8 followed by 2. Return a JSON array of 2 integers."
        pair = solve(q, compare=True, session=session("[2,8]"))["comparison"]
        self.assertEqual(pair["differences"], [0,1])
        self.assertEqual(pair["scope"], "literal_json")
