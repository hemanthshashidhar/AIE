import unittest
from unittest.mock import patch

from wording import coverage


class Wording(unittest.TestCase):
    def test_reference_coverage(self):
        results = coverage()
        self.assertEqual(results["original"]["majority_category_matches"], 30)
        self.assertEqual(results["rewrite"]["supported"], 0)
        self.assertEqual(results["rewrite_against_stripped"]["ids"], ["D01", "D03"])

    def test_excludes_original_every_time(self):
        calls = []

        def spy(query, train, vectors):
            excluded = set(vectors).difference(train)
            self.assertEqual(len(excluded), 1)
            calls.append(excluded.pop())
            return []

        with patch("wording.neighbors", spy):
            coverage()
        self.assertEqual(calls, [f"D{i:02d}" for i in range(1, 31)] * 3)

    def test_missing_case_stops_analysis(self):
        with patch("wording.load_cases", return_value=[]), self.assertRaises(ValueError):
            coverage()
