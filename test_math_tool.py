import json
from fractions import Fraction
from random import Random
import unittest
from unittest.mock import Mock

from math_tool import evaluate, operands, request_plan


class MathTool(unittest.TestCase):
    def test_explicit_numbers(self):
        self.assertEqual(operands("3 packs of 15.5 each, with 20% off."), ["3","15.5","20%"])
        for q in ["4-7 boxes", "2,750 plus 2", "1e3 times 2", "10 percent of 45",
                  "3 to - 2", "1/2 of 3", "7", "1 2 3 4 5 6 7 8 9", "003 and 9"]:
            with self.subTest(q=q):
                self.assertFalse(operands(q))

    def test_no_dynamic_operations(self):
        for plan in [[["shell","n0","n1"]],[["mul","n0","3"]],[["div","n0","s0"]],
                     [["add","n0","n0"]],[["mul","n0","n1"],["sub","n0","n1"]],
                     [["add",True,"n0"]], [["add","n0","n1"]]*7, {}, "bad"]:
            with self.subTest(plan=plan), self.assertRaises(ValueError):
                evaluate(["2","3"],json.dumps(plan))

    def test_resource_limits(self):
        with self.assertRaises(ValueError):
            evaluate(["1","0"],'[["div","n0","n1"]]')
        plan = [["mul","n0","n1"]]+[["mul",f"s{i}",f"s{i}"] for i in range(5)]
        with self.assertRaises(ValueError):
            evaluate(["999999999999999","999999999999999"],json.dumps(plan))

    def test_seeded_discount(self):
        rng = Random(2712)
        plan = '[["mul","n0","n1"],["mul","s0","n2"],["sub","s0","s1"]]'
        for _ in range(500):
            count, price, rate = rng.randint(1,99),rng.randint(1,5000),rng.randint(0,100)
            q = f"Buy {count} pens at {price} each, {rate}% off. Total?"
            result = evaluate(operands(q),plan)
            self.assertEqual(Fraction(result[-1]["value"]),Fraction(count*price*(100-rate),100))

    def test_repair_uses_only_validation_failure(self):
        fn=Mock(side_effect=["HIDDEN", '[["mul","n0","n1"]]'])
        self.assertEqual(request_plan("test",["2","3"],fn,4)[-1]["value"],"6")
        self.assertNotIn("HIDDEN",fn.call_args.args[0])
        self.assertEqual(fn.call_count,2)

    def test_abstention(self):
        fn=Mock(return_value="[]")
        self.assertIsNone(request_plan("test",["2","3"],fn,4))
        self.assertEqual(fn.call_count,1)


class MathIntegration(unittest.TestCase):
    def test_end_to_end(self):
        from aie_sdk import Client
        from test_policy import session
        model = session("I cannot count", '[["mul","n0","n1"]]')
        client = Client(session=model,remember=True)
        r = client.ask("I need 3 packs of 8 pens. How many pens?", mode="math")
        self.assertEqual(r["answer"],"24")
        self.assertEqual([u["role"] for u in r["usage"]],["math planner","math repair"])
        self.assertEqual(client.turns,0)
        self.assertEqual(r["inputs"],["3","8"])

    def test_budget_and_bad_output(self):
        from engine import solve
        from test_policy import session
        for budget in range(5):
            model = session(*["999999"]*4)
            r=solve("I have 4 bags of 3 items", mode="math", session=model, max_calls=budget)
            self.assertEqual(r["calls"],min(budget,2))
            self.assertNotIn("999999",r["answer"])
            self.assertEqual(r["route"],"Clarify")

    def test_no_hidden_inputs(self):
        from engine import solve
        from test_policy import session
        model = session('[["mul","n0","n1"]]')
        r=solve("3 pairs of 2", mode="math", session=model,
                turns=[dict(question="private 99", answer="secret")])
        self.assertEqual(r["answer"],"6")
        self.assertNotIn("private",model.ask.call_args.args[0])

    def test_safe_abstention(self):
        from engine import solve
        from test_policy import session
        model = session("unused")
        for q in ["2 bags, missing count", "23:15 and 14:12","solve 3x + 2 = 14","15% off 50"]:
            r=solve(q, mode="math", session=model)
            self.assertEqual(r["calls"],0)
        model.ask.assert_not_called()

    def test_baseline_reserves_last_call(self):
        from engine import solve
        from test_policy import session
        model = session('[["mul","n0","n1"]]')
        r = solve("8 packs of 3 each", mode="math", session=model, compare=True, max_calls=1)
        self.assertIsNone(r["raw"])
        self.assertEqual(r["answer"], "24")
