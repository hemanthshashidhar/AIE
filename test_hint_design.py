from collections import Counter
from itertools import permutations
import unittest
from unittest.mock import patch

from hint_design import ARMS, SUFFIX, cases, design, grade_choice, preflight
from prompting import guidance
from workflow import PREFIX


class HintDesign(unittest.TestCase):
    def test_preflight_does_not_contact_any_provider(self):
        with patch("socket.socket.connect", side_effect=AssertionError):
            self.assertEqual(preflight(), dict(mode="offline", questions=7, jobs=21,
                prompt_characters=dict(raw=1770, standard=2267, guided=3463), model_calls=0))

    def test_balanced_order_and_prompt_isolation(self):
        jobs = design()
        self.assertEqual(jobs, design())
        orders = [tuple(row["arm"] for row in jobs[i:i+3]) for i in range(0, 21, 3)]
        self.assertEqual(set(orders[:6]), set(permutations(ARMS)))
        self.assertEqual(Counter(j["arm"] for j in jobs), dict.fromkeys(ARMS, 7))
        for key, profile, request, _ in cases():
            prompts = {row["arm"]:row["prompt"] for row in jobs if row["id"] == key}
            self.assertEqual(prompts["raw"], request + SUFFIX)
            self.assertEqual(prompts["standard"], PREFIX + prompts["raw"])
            self.assertTrue(prompts["guided"].endswith(prompts["standard"]))
            self.assertEqual(guidance(request)[0], profile)
            self.assertIn(guidance(request)[1], prompts["guided"])

    def test_keys_do_not_affect_prompts(self):
        jobs = design()
        fixtures = [[key,p,q,"PRIVATE"] for key,p,q,_ in cases()]
        with patch("hint_design.cases", return_value=fixtures):
            self.assertEqual(design(), jobs)

    def test_refuse_unversioned_changes(self):
        with patch("hint_design.DATA_ID", "changed"), self.assertRaises(ValueError):
            design()
        with patch("hint_design.DESIGN_ID", "changed"), self.assertRaises(ValueError):
            design()

    def test_strict_choice(self):
        for value in ["a", "A.", "A or B", "A\nB", "The answer is C", "", "D"]:
            self.assertEqual(grade_choice(value), "invalid")
        self.assertEqual(grade_choice("  A\n"), "A")
        self.assertEqual(grade_choice("B", True), "truncated")
