import json
import unittest
from decimal import Decimal
import httpx
from aie import CallLimit, estimate, completion, grade, load_cases


class Checks(unittest.TestCase):
    def test_cases(self):
        cases = load_cases()
        self.assertEqual(len(cases), 30)
        self.assertEqual(len({c["id"] for c in cases}), 30)
        for group in ("math", "format", "context"):
            self.assertEqual(sum(c["category"] == group for c in cases), 10)
        for c in cases:
            self.assertTrue(grade(c["category"], c["expected"], c["expected"]))
            self.assertFalse(grade(c["category"], c["expected"], "incorrect"))

    def test_math_keys(self):
        values = [847293*175*36/1000, 500-3*79.5, sum([-8,3,12,15])/4,
                  60-48+17,13*7/2,913%17,750*.8*.9,-4,3/8+.125,143//12]
        for c, v in zip(load_cases()[:10], values, strict=True):
            self.assertTrue(grade("math", c["expected"], str(v)))

    def test_strict(self):
        self.assertFalse(grade("format","007","7"))
        self.assertFalse(grade("context","red","red."))
        for text in ["NaN","1 kg","1e0","1 and 2"]:
            self.assertFalse(grade("math","1",text))
        self.assertTrue(grade("math","1","1.00"))

    def call(self, usage, status=200, budget=None):
        def route(req):
            self.assertEqual(json.loads(req.content)["provider"],
                             {"only":["mock"], "allow_fallbacks":False})
            self.assertEqual(json.loads(req.content)["messages"],
                             [{"role":"user","content":"question"}])
            return httpx.Response(status, json={"choices":[{"message":{"content":"answer"}}],
                "model":"test","provider":"mock","usage":usage})
        with httpx.Client(transport=httpx.MockTransport(route)) as client:
            return completion(client, "fixture", "test", "question", provider="mock",
                              budget=budget or CallLimit(1))

    def test_meter(self):
        reply = self.call({"cost":0.0001,"total_tokens":12})
        self.assertEqual(reply.cost,Decimal("0.0001"))
        self.assertEqual(reply.tokens,12)
        self.assertEqual(reply.answer,"answer")

    def test_missing_cost(self):
        with self.assertRaises(KeyError):
            self.call({"total_tokens":12})

    def test_invalid_cost(self):
        with self.assertRaises(ValueError):
            self.call({"cost":-1,"total_tokens":12})

    def test_rate_limit(self):
        with self.assertRaises(httpx.HTTPStatusError):
            self.call({},429)

    def test_failed_call_consumes_attempt(self):
        budget = CallLimit(1)
        with self.assertRaises(httpx.HTTPStatusError):
            self.call({}, 429, budget)
        with self.assertRaises(RuntimeError):
            self.call({}, 429, budget)

    def test_zero_budget(self):
        with self.assertRaises(RuntimeError):
            self.call({}, budget=CallLimit(0))
        with self.assertRaises(ValueError):
            CallLimit(-1)

    def test_price(self):
        self.assertEqual(estimate(30, 500, Decimal("1"), Decimal("2")), Decimal("0.02268"))

    def test_bad_price(self):
        for rate in ("NaN", "-1", "Infinity"):
            with self.assertRaises(ValueError):
                estimate(1, 500, Decimal(rate), Decimal("1"))
