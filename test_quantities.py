from fractions import Fraction
from random import Random
import unittest
from unittest.mock import Mock, patch

from engine import solve
from quantities import convert, quantity


class Quantities(unittest.TestCase):
    def test_conversions(self):
        for q, expected in [
            ("32 °F to °C", "0 °C"), ("-40 °C in °F", "-40 °F"),
            ("Convert 0 K to celsius", "-273.15 celsius"), ("273.15 kelvin to °C", "0 °C"),
            ("5 inches in cm", "12.7 cm"), ("1 lb to g", "453.59237 g"),
            ("2.5 L to mL", "2500 mL"), ("What is 1 mile in km?", "1.609344 km"),
            ("1 min in hours", "1/60 hours"), ("1 m in mm", "1000 mm"),
        ]:
            with self.subTest(q=q):
                self.assertEqual(quantity(q)[0], expected)

    def test_temperature_and_lengths(self):
        rng = Random(27)
        for _ in range(250):
            n = rng.randint(-2000, 5000)
            value = Fraction(n,10)
            self.assertEqual(convert(value,"celsius","fahrenheit"), Fraction(9*n+1600,50))
            self.assertEqual(convert(value,"feet","cm"), 12*value*Fraction(254,100))

    def test_clock(self):
        self.assertEqual(quantity("Minutes between 23:48 and 00:17 the following day.")[0], "29")
        self.assertEqual(quantity("How many minutes from 4:10 to 5:30?")[0], "80")
        self.assertEqual(quantity("minutes from 8:00 to 8:00 next day")[0], "1440")

    def test_unsupported_and_ambiguous(self):
        for q in ["4 Mg in g", "12 ML to L", "0 kg to feet", "23:48 to 00:10",
                  "minutes from 23:48 to 00:17", "minutes between 25:00 and 26:00",
                  "mean of 1,000 and 3,000", "median of 3", "sum of 1 and 2 plus tax",
                  "2 kg to lb with 3 decimal places", "50% off -8", "120% off 10",
                  "-1 K to °F", "-274 celsius to K", "7 to 8", "2 months in days"]:
            with self.subTest(q=q):
                self.assertIsNone(quantity(q))

    def test_lists(self):
        for q, expected in [
            ("mean of -8, 3, 12, 15", "5.5"), ("average of 1, 3 and 4", "8/3"),
            ("sum of 0.1 and 0.2", "0.3"), ("median of 8, 2, 3, and 4", "3.5"),
            ("minimum of 8, -12", "-12"), ("maximum of 100 and 101", "101"),
            ("15% off 249.50", "212.075"),
        ]:
            self.assertEqual(quantity(q)[0], expected)

    @patch("engine.research")
    def test_skip_providers(self, web):
        s = Mock()
        result = solve("convert 1.2 km to m", session=s, web=True)
        self.assertEqual(result["answer"], "1200 m")
        self.assertEqual(result["calls"], 0)
        web.assert_not_called()
        s.ask.assert_not_called()
