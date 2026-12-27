import json
from pathlib import Path
import unittest
from unittest.mock import patch

from aie import load_cases
from transfer import Index, diagnostic


class Transfer(unittest.TestCase):
    def test_measured_counts(self):
        result = diagnostic()
        self.assertEqual(result["correct"], ["D04","D12","D22","D25"])
        self.assertEqual(result["incorrect"], ["D08"])
        self.assertEqual(result["abstained"],25)
        self.assertEqual(result["false_accepts"],[14,18])

    def test_refit_after_exclusion(self):
        observed = []
        original = Index.__init__
        def record(instance, rows):
            observed.append([r["id"] for r in rows])
            original(instance, rows)
        with patch.object(Index, "__init__", record):
            diagnostic()
        self.assertEqual(len(observed),31)
        for i, ids in enumerate(observed[1:],1):
            self.assertEqual(len(ids),29)
            self.assertNotIn(f"D{i:02d}",ids)

    def test_no_keys_or_order_dependency(self):
        cases = load_cases()
        a = Index(cases)
        b = Index([{k:v for k,v in row.items() if k!="expected"} for row in reversed(cases)])
        queries = json.loads(Path(__file__).with_name("paraphrases.json").read_text())
        for q in queries.values():
            self.assertEqual(a.predict(q),b.predict(q))
        self.assertIsNone(a.predict(""))

    def test_unrelated_controls_unique(self):
        controls = json.loads(Path(__file__).with_name("domain_controls.json").read_text())
        self.assertEqual(len(set(controls)),20)
