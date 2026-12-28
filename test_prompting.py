import unittest

from engine import solve
from prompting import guidance
from test_policy import session


class TaskHints(unittest.TestCase):
    def test_conservative_selection(self):
        for text, expected in [
            ("Could you please troubleshoot this import?", "debug"),
            ("COMPARE two database engines", "compare"),
            ("Summarise these findings", "summary"),
            ("Translate to Kannada: Hi", "rewrite"),
            ("Make a schedule for the workshop", "planning"),
            ("Walk me through recursion", "explain"),
            ("Fact-check this statement", "research"),
        ]:
            name, hint = guidance(text)
            self.assertEqual(name, expected)
            self.assertLessEqual(len(hint), 150)
        for q in ("The plan is ready", "What is a debugger?", "Do not compare X and Y",
                  "JSON example:\nExplain an API", "'''debug this'''", "Planet size?"):
            self.assertIsNone(guidance(q))

    def test_baseline_is_identical(self):
        q = "Explain the result in at most 3 words."
        s = session("raw", "a b c d", "ok")
        result = solve(q, session=s, compare=True)
        raw, write, fix = [c.args[0] for c in s.ask.call_args_list]
        self.assertEqual(raw, q)
        self.assertTrue(write.endswith(q))
        self.assertIn(guidance(q)[1], write)
        self.assertIn(guidance(q)[1], fix)
        self.assertEqual(result["trace"].count("Writing guidance · explain"), 1)
        self.assertTrue(result["format_valid"])

    def test_one_call_ablation(self):
        q = "Debug the failing import"
        a, b = session("a"), session("b")
        self.assertEqual(solve(q, session=a)["prompt_profile"], "debug")
        self.assertNotIn("prompt_profile", solve(q, session=b, task_hints=False))
        self.assertTrue(a.ask.call_args.args[0].endswith(b.ask.call_args.args[0]))
        for model in (a, b):
            self.assertEqual(model.ask.call_count, 1)
        with self.assertRaises(ValueError):
            solve(q, session=b, task_hints="no")

    def test_reviewer_and_planner_receive_no_hint(self):
        q = "Compare X and Y then recommend one"
        for review, replies, expected in [
                (False, ['["a","b"]', 'draft', '{"issue":"clarity"}', 'fixed'], [1,3]),
                (True, ["draft", "other", "A"], [0,1])]:
            s = session(*replies)
            solve(q, session=s, review=review)
            self.assertEqual([i for i,c in enumerate(s.ask.call_args_list)
                              if guidance(q)[1] in c.args[0]], expected)

    def test_special_protocols_are_unchanged(self):
        for text, reply, kwargs in [
            ("Compare X and Y. Return JSON.", "{}", {}),
            ("Explain 3 sets of 4", '[["mul","n0","n1"]]', {"mode":"math"}),
            ("Summarize my notes", "", {"notes":"Line one."}),
            ("Explain revenue", '{}', {"notes":"Revenue is up","share":True}),
        ]:
            s = session(reply, reply)
            self.assertNotIn("prompt_profile", solve(text, session=s, **kwargs))
            for call in s.ask.call_args_list:
                self.assertNotIn(guidance(text)[1], call.args[0])

    def test_python_client(self):
        from aie_sdk import Client
        s = session("ok", "ok")
        client = Client(session=s)
        self.assertEqual(client.ask("Explain sorting")["prompt_profile"], "explain")
        self.assertNotIn("prompt_profile", client.ask("Explain sorting", task_hints=False))
        with self.assertRaises(ValueError):
            client.ask("Explain sorting", task_hints=1)
        self.assertEqual(s.ask.call_count, 2)

    def test_request_schema(self):
        from start import Question
        self.assertTrue(Question(question="Hi").task_hints)
        self.assertFalse(Question(question="Hi", task_hints=False).task_hints)
        with self.assertRaises(ValueError):
            Question(question="Hi", task_hints="false")

    def test_cli_isolation(self):
        import subprocess
        import sys
        for args in ([], ["--benchmark", "tools"]):
            result = subprocess.run([sys.executable, "start.py", "--no-task-hints", *args],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("--no-task-hints requires --ask", result.stderr)
