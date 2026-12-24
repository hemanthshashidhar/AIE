import hashlib
import json
from collections import Counter
from pathlib import Path
import unittest

from aie import grade, load_cases
from make_holdout import build
from paired import plan


class Holdout(unittest.TestCase):
    def test_frozen(self):
        data = Path(__file__).with_name("heldout_v1.json").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "ff04f97d28207da207822524de0ff0368534e24761cd1540abdd388f40173fc1")
        self.assertEqual(json.loads(data), build())

    def test_design(self):
        cases = build()
        self.assertEqual(Counter(c["category"] for c in cases), dict(math=30, format=30, context=30))
        groups = Counter(c["family"] for c in cases)
        self.assertEqual(sorted(groups.values()), [6]*15)
        prompts = {c["prompt"] for c in cases}
        self.assertEqual(len(prompts), 90)
        self.assertTrue(prompts.isdisjoint(c["prompt"] for c in load_cases()))
        self.assertEqual(len(plan(cases)["jobs"]), 360)
        for c in cases:
            self.assertTrue(grade(c["category"], c["expected"], c["expected"]))
            if c["category"] == "context" and c["expected"] != "UNKNOWN":
                self.assertIn(c["expected"], c["prompt"].split(" Copy the exact")[0])

    def test_hand_checked_math(self):
        answers = {"gcd":[7,4,9,1,14,18], "pairs":[91,496,990,300,861,2556],
                   "linear":[-3,-2,-1,0,1,2], "scale":[210,400,810,1960,2800,3240],
                   "walk":[-5,15,22,-19,-8,25]}
        for family, keys in answers.items():
            self.assertEqual([int(c["expected"]) for c in build() if c["family"] == family], keys)
