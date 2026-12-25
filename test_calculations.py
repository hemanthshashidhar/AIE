from unittest import TestCase
from unittest.mock import Mock, patch
from engine import solve
from calculations import calculate_plan


class Plans(TestCase):
    def test_order(self):
        rows = calculate_plan("net = gross - tax; tax = 12% of gross; gross = 120 * 35")
        self.assertEqual([r["name"] for r in rows], ["gross","tax","net"])
        self.assertEqual(rows[-1]["value"],"3696")
        self.assertEqual(rows[-1]["depends_on"],["gross","tax"])

    def test_exact(self):
        rows = calculate_plan("third = 1/3; whole = third*3; z = -0.3 + 0.1 + 0.2")
        self.assertEqual([r["value"] for r in rows],["1/3","1","0"])

    def test_refuses(self):
        for text in ["x=x", "x=y; y=x","x=1;x=2","x=y+1","x=1/0","x=1**9","a=abs(4)",
                     "x=1e7","x=1//2","x=True","x=1.2.3","x=1; break", ""]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                calculate_plan(text)

    def test_bounded(self):
        with self.assertRaises(ValueError):
            calculate_plan(";".join(f"x{i}=1" for i in range(13)))
        with self.assertRaises(ValueError):
            calculate_plan("a=999999999999999999999999999999;" +
                           ";".join(f"{c}={p}*{p}" for p,c in zip("abcd","bcde")))

    @patch("engine.research")
    def test_no_external(self, web):
        session=Mock()
        for text in ["calc: x=5; y=x/2","Calc: secret=1; y=1/0"]:
            r=solve(text,session=session,compare=True,web=True)
            self.assertEqual(r["calls"],0)
        self.assertEqual(r["steps"],[])
        session.ask.assert_not_called()
        web.assert_not_called()

    def test_seeded_shuffled_budgets(self):
        from fractions import Fraction
        from random import Random
        rng = Random(25)
        for _ in range(500):
            a, b, c = rng.randint(1,100000), rng.randint(1,99), rng.randint(0,50000)
            lines = [f"income = {a}", f"fee = {b}% of income", f"cost = {c}",
                     "balance = income - fee - cost"]
            rng.shuffle(lines)
            result = solve("calc: " + "; ".join(lines))
            got = next(Fraction(s["value"]) for s in result["steps"] if s["name"] == "balance")
            self.assertEqual(got, Fraction(a*(100-b)-100*c, 100))
            self.assertEqual(result["calls"], 0)
