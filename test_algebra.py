import unittest
from unittest.mock import Mock, patch
from fractions import Fraction
from engine import solve
from algebra import equation


class Algebra(unittest.TestCase):
    def test_affine_grid(self):
        for a in range(-4,5):
            for b in range(-3,4):
                if a != b:
                    with self.subTest(a=a,b=b):
                        expected=Fraction(7,a-b)
                        self.assertEqual(equation(f"{a}x + 2 = {b}x + 9")[0],f"x = {expected}")

    def test_special(self):
        self.assertEqual(equation("x - x = 0")[0],"All real x")
        self.assertEqual(equation("2x = 2x + 3")[0],"No solution")
        self.assertEqual(equation("Solve for x: x/3 = -2")[0],"x = -6")

    def test_non_linear_and_unsupported(self):
        for question in ["2**x = 4","1/x=2","x*x=9","x/0=3","sin(x) = 0","x = x = 1"]:
            self.assertIsNone(equation(question))

    @patch("engine.research")
    def test_no_network(self, web):
        s=Mock()
        result=solve("Solve 3(x + 4) = 2x + 19",session=s,web=True)
        self.assertEqual(result["answer"],"x = 7")
        self.assertIn("33 on both sides",result["check"])
        web.assert_not_called()
        s.ask.assert_not_called()
