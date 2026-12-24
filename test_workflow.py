import unittest
from unittest.mock import Mock
from aie import load_cases
from workflow import run, check


class Workflow(unittest.TestCase):
    def test_no_spurious_flags_on_development_keys(self):
        for case in load_cases():
            self.assertIsNone(check(case["prompt"], case["expected"]), case["id"])

    def test_same_start_and_one_repair(self):
        prompt = "25% of 80, then multiply by 3. Return only a plain decimal number."
        starts = {}
        for arm in ("raw", "prompt", "selective", "fixed"):
            generate = Mock(side_effect=["61", "62"])
            value, calls = run(prompt, arm, generate)
            starts[arm] = generate.call_args_list[0].args[0]
            self.assertEqual(calls, generate.call_count)
            self.assertEqual(calls, 2 if arm in ("fixed", "selective") else 1)
            self.assertEqual(value, "62" if calls == 2 else "61")
        self.assertEqual(starts["raw"], prompt)
        self.assertEqual(starts["fixed"], starts["selective"])
        self.assertEqual(starts["prompt"], starts["selective"])

    def test_unsupported_answer_does_not_imply_correctness(self):
        prompt = "2 plus 3. Return only a plain decimal number."
        self.assertIsNone(check(prompt, "9"))
        self.assertIsNotNone(check(prompt, "9 km"))
        self.assertEqual(run(prompt, "selective", lambda _: "9")[1], 1)
        self.assertEqual(run(prompt, "fixed", lambda _: "9")[1], 2)

    def test_span_and_format(self):
        self.assertIsNotNone(check(load_cases()[20]["prompt"], "green"))
        self.assertIsNotNone(check(load_cases()[10]["prompt"], " extra "))
