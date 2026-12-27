import unittest
from unittest.mock import patch

from engine import solve
from intent import missing_input
from test_policy import session


class Intent(unittest.TestCase):
    @patch("engine.research")
    def test_missing_input_skips_network(self, web):
        model = session("ignored")
        requests = [
            "Summarize this.", "Summarise my notes", "Please summarize the following:",
            "Can you explain this?", "Could you please rewrite it?",
            "Translate this into Kannada", "Translate the following text:",
            "Debug my code", "Review this function", "Fix this error",
            "Compare these two", "Which one is better?", "Compare both options",
        ]
        for q in requests:
            with self.subTest(q=q):
                result=solve(q,session=model,compare=True,web=True)
                self.assertEqual(result["route"],"Clarify")
                self.assertEqual(result["calls"],0)
                self.assertIn("Missing",result["check"])
        model.ask.assert_not_called()
        web.assert_not_called()

    def test_specific_requests_untouched(self):
        for q in ["Summarize the history of Kannada", "Translate hello to Kannada",
                  "Translate this into Kannada: a blue sky", "What does this word mean: lucid?",
                  "Explain this code: print(1)", "Debug my code\nprint(foo)",
                  "Compare SQLite and Postgres", "Which one is better, rice or wheat?",
                  "Summarize this: Time is limited.", "Review this function f(x) = x*x",
                  "Compare these two plans A and B", "Simplify this expression 3x + 7"]:
            with self.subTest(q=q):
                self.assertIsNone(missing_input(q))

    def test_follow_up_uses_context(self):
        model = session("short summary")
        r = solve("summarize it", session=model, turns=[dict(question="topic",answer="background")])
        self.assertEqual(r["calls"],1)
        self.assertIn("background",model.ask.call_args.args[0])

    def test_persistent_facts_are_not_an_implicit_source(self):
        model = session("unused")
        r = solve("rewrite it",session=model,facts={"rewrite":"private"})
        self.assertEqual(r["calls"],0)
        self.assertNotIn("private",str(r))

    def test_local_tools_still_take_priority(self):
        self.assertEqual(solve("sum score",table="score\n1\n2")["answer"],"3")
        self.assertEqual(solve("calc: x=3")["answer"],"x = 3")
