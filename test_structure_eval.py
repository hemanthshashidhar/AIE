from unittest import TestCase
from unittest.mock import patch

from structure_eval import evaluate, fixtures


class Replay(TestCase):
    def test_mixed_json(self):
        with patch("socket.socket.connect",side_effect=AssertionError("network")):
            report = evaluate()
        self.assertEqual(report["mode"],"synthetic")
        self.assertEqual(report["pairs"],600)
        self.assertEqual(report["wins"],75)
        self.assertEqual(report["losses"],0)
        self.assertEqual(report["control_calls"]-report["enhanced_calls"],150)
        self.assertEqual(report["valid_but_wrong"],{"wrong_value":75})
        self.assertEqual(report["invalid_final"],75)
        self.assertEqual(report["literal_route"], dict(exact=600, calls=0, selected=600,
                                                        wins=150, losses=0, valid_but_wrong=0))

    def test_repeatable(self):
        self.assertEqual(list(fixtures()),list(fixtures()))
