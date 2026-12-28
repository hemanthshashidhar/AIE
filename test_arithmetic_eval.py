import unittest
from unittest.mock import Mock

from arithmetic_eval import evaluate
from calculations import calculate_plan
from engine import solve


class ArithmeticBoundaries(unittest.TestCase):
    def test_regression_families(self):
        totals = evaluate()
        self.assertEqual(len(totals), 6)
        for family, counts in totals.items():
            self.assertEqual(counts, {"correct": 25}, family)

    def test_ambiguous_rate_never_reaches_model(self):
        session = Mock()
        for question in ("1/2% of 50", "Compute 1 ÷ -2% of 50?", "3 / + .5% of 40"):
            result = solve(question, session=session, compare=True)
            self.assertEqual(result["route"], "Clarify")
            self.assertIn("percentage", result["answer"])
            with self.assertRaises(ValueError):
                calculate_plan("x = " + question)
        session.ask.assert_not_called()

    def test_explicit_grouping(self):
        for expression, expected in [
                ("1 / (2% of 50)", "1"), ("1 + 2% of 50", "2"),
                ("4 * .5% of 25", "0.5"), ("-5% of 10", "-0.5"),
                ("-2/3", "-2/3"), ("1/3 + 1/6", "0.5")]:
            with self.subTest(expression=expression):
                self.assertEqual(solve(expression)["answer"], expected)
                self.assertEqual(calculate_plan("out = "+expression)[0]["value"], expected)

    def test_unsafe_or_invalid_syntax(self):
        for text in ("1/(2-2)", "9//2", "1**2/4", "1/3; b=4", "1/3\nx=2"):
            self.assertEqual(solve(text)["route"], "Clarify")
        with self.assertRaises(ValueError):
            calculate_plan("rate2 = 5; bad = rate2% of 100")

    def test_prose_does_not_become_calculator_input(self):
        from test_policy import session
        self.assertEqual(solve("Explain 2% of revenue", session=session("ok"))["answer"], "ok")

    def test_parenthesized_rate(self):
        for expr, expected in [("(1/2)% of 50", "0.25"), ("(1 / 3)% of 100", "1/3")]:
            self.assertEqual(solve(expr)["answer"], expected)
            self.assertEqual(calculate_plan("x="+expr)[0]["value"], expected)
        self.assertEqual(solve("(1/0)% of 40")["route"], "Clarify")
        self.assertEqual(solve("4 / (1/2)% of 40")["route"], "Clarify")

    def test_calendar_inputs_do_not_become_arithmetic(self):
        s = Mock()
        for text in ("2025/10/31", "28-12-2026", "12/28/2026", "What is 2024-02-29?"):
            result = solve(text, session=s, compare=True)
            self.assertEqual(result["route"], "Clarify")
            self.assertIn("date", result["answer"])
        s.ask.assert_not_called()
        self.assertEqual(solve("Calculate 2025/10/31")["answer"], "405/62")
        self.assertEqual(solve("2026 - 12 - 28")["answer"], "1986")
        self.assertEqual(solve("10/2/5")["answer"], "1")
        self.assertEqual(solve("2025/10/31", notes="Launch 2025/10/31")["route"], "Passage retrieval")
