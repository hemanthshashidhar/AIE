import re
import unittest

from fastapi.testclient import TestClient
from conversation import select_context
from engine import solve
from start import app_for
from test_policy import session


def pair(text):
    return dict(question=text, answer="example")


class Conversation(unittest.TestCase):
    def test_relevance_and_order(self):
        turns = [pair("oranges"), pair("bridge design"), pair("pear"), pair("second"), pair("last")]
        context, selected = select_context("what about the bridge?", turns)
        self.assertEqual(selected, [1, 3, 4])
        self.assertNotIn("oranges", context)
        self.assertLess(context.index("bridge"), context.index("last"))

    def test_caps(self):
        self.assertEqual(select_context("hello", [pair("hello")] * 8)[1], [4, 5, 6, 7])
        self.assertEqual(select_context("hello", [pair("x"*1100)] * 3)[1], [1, 2])
        for bad in [[pair("x")] * 9, [pair("x"*4001)], [pair("")], [{"answer":"a"}]]:
            with self.assertRaises(ValueError):
                select_context("hello", bad)

    def test_long_latest_stops_instead_of_using_stale_turn(self):
        s = session("unused")
        r = solve("repeat that", session=s, turns=[pair("old"), pair("x"*3000)])
        self.assertEqual(r["route"], "Clarify")
        s.ask.assert_not_called()

    def test_no_context_on_local_routes_or_raw_local_comparison(self):
        for kwargs in [dict(notes="fruit pears", share=True), dict(facts={"fruit":"pear"}),
                       dict(facts={}), dict(notes="unrelated"), dict(table="x\n2")]:
            s = session("{}", "{}", "{}")
            r = solve("fruit", session=s, turns=[pair("PRIVATE")], compare=True, **kwargs)
            self.assertFalse(r.get("context_eligible"))
            self.assertNotIn("PRIVATE", str(s.ask.call_args_list))
        s = session("4")
        solve("2+2", session=s, compare=True, turns=[pair("PRIVATE")])
        self.assertNotIn("PRIVATE", str(s.ask.call_args_list))

    def test_planning_and_baseline_share_context(self):
        s = session("raw", '["task one","task two"]', "answer")
        r = solve("explain it", session=s, turns=[pair("bridges")], compare=True, mode="plan")
        self.assertEqual(r["calls"], 3)
        self.assertTrue(all("bridges" in call.args[0] for call in s.ask.call_args_list))
        self.assertNotIn("bridges", str(r))

    def test_stateless_http(self):
        s = session("A", "B", "C")
        with TestClient(app_for(s)) as client:
            client.headers["x-aie"] = re.search('"X-AIE":"([^"]+)"',client.get("/").text)[1]
            q = dict(question="What next?", turns=[pair("PRIVATE")])
            self.assertEqual(client.post("/ask", json=q).json()["context_positions"], [0])
            self.assertIn("PRIVATE", s.ask.call_args.args[0])
            for payload in [dict(question="New question"), dict(q, recall=True)]:
                self.assertEqual(client.post("/ask",json=payload).json()["context_positions"], [])
                self.assertNotIn("PRIVATE", s.ask.call_args.args[0])
            self.assertEqual(client.post("/ask",json=dict(q,turns=q["turns"]*9)).status_code,422)
