import json
import unittest

from literal_json import project


class Projection(unittest.TestCase):
    def test_record(self):
        q = 'City is ಬೆಂಗಳೂರು. Ticket is "007". Count is -2. Return JSON with only keys count, city and ticket.'
        self.assertEqual(json.loads(project(q)), {"count":-2,"city":"ಬೆಂಗಳೂರು","ticket":"007"})

    def test_arrays(self):
        for values, kind, expected in [
                ("2 followed by -3", "integers", [2,-3]),
                ('"North Wing" followed by 007', "strings", ["North Wing","007"]),
                ('"a,b" followed by "true"', "strings", ["a,b","true"])]:
            q = f"In order, use {values}. Return a JSON array of 2 {kind}."
            self.assertEqual(json.loads(project(q)), expected)

    def test_abstain_on_extra_instructions_and_ambiguous_values(self):
        suffix = ". Return JSON with only keys name and age."
        for source in ["Name is Alex. Age is unknown", "Name is Alex. Age is 07",
                       "Name is Alex. Age is 10. Age is 12", "Age is 10",
                       "Name is Alex. Age is 10. Sex is female",
                       "Name is Alex. Age is 10 or 11", "Name is Alex. Age is true",
                       'Name is "\\ud800". Age is 10', "Name is Alex. Age is 2.5"]:
            self.assertIsNone(project(source + suffix), source)
        for q in ["City is Pune. Return JSON with only keys city and City.",
                  "City is Pune. Return JSON with only key city. Translate into French.",
                  "City is Pune. Return JSON with key city.",
                  "In order, use 5 followed by 3. Return a JSON array of 3 integers.",
                  "In order, use 5 followed by 3. Return a JSON array of 2 integers. Sort them.",
                  "In order, use 2 followed by 007. Return a JSON array of 2 integers."]:
            self.assertIsNone(project(q), q)

class Routing(unittest.TestCase):
    q = "Color is red. Amount is 12. Return JSON with only keys color and amount."

    def test_local_even_when_live_session_exists(self):
        from engine import solve
        from test_policy import session
        s = session("unused")
        result = solve(self.q, session=s, review=True, turns=[dict(question="old", answer="private")])
        self.assertEqual(result["route"], "Literal JSON")
        self.assertEqual(result["calls"], 0)
        self.assertEqual(result["context_positions"], [])
        self.assertFalse(result["context_eligible"])
        s.ask.assert_not_called()

    def test_source_priority_and_fallback(self):
        from engine import solve
        from test_policy import session
        from unittest.mock import patch
        with patch("engine.research", return_value=[]):
            for options in [dict(notes="Color is blue"), dict(facts={"color":"blue"}),
                            dict(web=True), dict(mode="math")]:
                self.assertNotEqual(solve(self.q, **options)["route"], "Literal JSON")
        r = solve(self.q + " Add one to the amount.", session=session('{"color":"red","amount":13}'))
        self.assertEqual(r["route"], "Format check")
        self.assertEqual(r["calls"], 1)

    def test_copy_and_abstention_controls(self):
        from literal_eval import evaluate
        from unittest.mock import patch
        with patch("socket.socket.connect", side_effect=AssertionError("Network")):
            report = evaluate()
        self.assertEqual(len(report), 8)
        for group, stats in report.items():
            label = "exact" if group in {"record","strings","integers"} else "abstained"
            self.assertEqual(stats, {label:40}, group)

    def test_offline_entry_point(self):
        from pathlib import Path
        import subprocess
        import sys
        cli = Path(__file__).with_name("offline.py")
        raw = subprocess.check_output([sys.executable, "-S", str(cli), "--ask", self.q], text=True)
        result = json.loads(raw)
        self.assertEqual(result["route"], "Literal JSON")
        self.assertEqual(result["calls"], 0)
        self.assertEqual(json.loads(result["answer"]), {"color":"red", "amount":12})
