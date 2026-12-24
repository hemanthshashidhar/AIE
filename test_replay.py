import json
import unittest
from unittest.mock import patch

from replay import replay, scenario


class ReplayTests(unittest.TestCase):
    def test_complete(self):
        report = replay(scenario("complete"), 3)
        self.assertEqual((report["correct"], report["wrong"], report["failed"]), (2, 1, 0))
        self.assertEqual(report["total_fixture_cost"], "0.0002")
        self.assertEqual(report["rows"][2]["cost"], "0")
        self.assertIsNone(report["halt"])

    def test_unknown_stops(self):
        for name in ("timeout", "limited", "missing"):
            with self.subTest(name=name):
                report = replay(scenario(name), 3)
                self.assertEqual(report["halt"], "unknown_cost")
                self.assertEqual((report["failed"], report["skipped"]), (1, 1))
                self.assertEqual(report["known_fixture_cost"], "0.0001")
                self.assertIsNone(report["total_fixture_cost"])

    def test_bad_charges(self):
        for value in (None, True, "NaN", -1, "free", "Infinity"):
            events = scenario("complete")
            events[0]["usage"]["cost"] = value
            report = replay(events, 3)
            self.assertEqual(report["attempted"], 1)
            self.assertIsNone(report["total_fixture_cost"])

    def test_billed_malformed(self):
        report = replay(scenario("malformed"), 3)
        self.assertEqual(report["failed"], 1)
        self.assertEqual(report["total_fixture_cost"], "0.0002")
        self.assertEqual(report["attempted"], 3)

    def test_budget(self):
        for n in (0, 1, 2):
            report = replay(scenario("complete"), n)
            self.assertEqual(report["attempted"], n)
            self.assertEqual(report["halt"], "call_limit")

    def test_mismatched_route(self):
        events = scenario("complete")
        events[0]["provider"] = "different"
        report = replay(events, 3)
        self.assertEqual(report["halt"], "route_mismatch")
        self.assertEqual(report["correct"], 0)
        self.assertEqual(report["total_fixture_cost"], "0.0001")

    def test_no_network_or_text_leaks(self):
        events = scenario("complete")
        events[0]["choices"][0]["message"]["content"] = "PRIVATE_ANSWER"
        with patch("socket.socket.connect", side_effect=AssertionError):
            report = replay(events, 3)
            self.assertEqual(report, replay(events, 3))
        self.assertNotIn("PRIVATE_ANSWER", json.dumps(report))
        self.assertNotIn("5337945.9", json.dumps(report))

    def test_cost_limit_before_transport(self):
        with patch("replay.completion", side_effect=AssertionError):
            report = replay(scenario("complete"), 3, "0.00099")
        self.assertEqual(report["halt"], "cost_limit")
        self.assertEqual(report["attempted"], 0)

    def test_boundary_and_release(self):
        report = replay(scenario("complete"), 3, "0.0011")
        self.assertEqual(report["attempted"], 2)
        self.assertEqual(report["total_fixture_cost"], "0.0002")
        self.assertEqual(report["halt"], "cost_limit")

    def test_unexpected_price(self):
        events = scenario("complete")
        events[0]["usage"]["cost"] = "0.002"
        report = replay(events, 3, "0.001")
        self.assertEqual(report["halt"], "reserve_exceeded")
        self.assertEqual(report["total_fixture_cost"], "0.002")
        self.assertEqual(report["attempted"], 1)

    def test_billed_invalid_token_usage(self):
        events = scenario("complete")
        del events[0]["usage"]["total_tokens"]
        report = replay(events, 3)
        self.assertEqual(report["failed"], 1)
        self.assertEqual(report["total_fixture_cost"], "0.0002")

    def test_negative_cap(self):
        with self.assertRaises(ValueError):
            replay(scenario("complete"), 3, "-0.01")
