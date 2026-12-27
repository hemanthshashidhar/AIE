import unittest
from unittest.mock import patch

from engine import solve
from python_check import detect
from test_policy import session


class Signatures(unittest.TestCase):
    def test_positional_and_defaults(self):
        spec = detect("Write a Python function called scale(x, factor=2) to scale x.")
        self.assertFalse(spec.errors("def scale(x: float, factor: int=2): return x*factor"))
        for signature in ["factor, x", "x, factor", "x, factor=3", "x, *, factor=2", "x, y=2"]:
            with self.subTest(signature=signature):
                self.assertTrue(spec.errors(f"def scale({signature}): return x"))

    def test_empty_and_keyword_only(self):
        spec = detect("Implement Python function ready()")
        self.assertTrue(spec.errors("def ready(flag): return flag"))
        spec = detect("Please create a Python function find(data, /, *, limit=4)")
        self.assertFalse(spec.errors("def find(data, /, *, limit=4): return data[:limit]"))
        self.assertTrue(spec.errors("def find(data, limit=4): return data[:limit]"))

    def test_refuse_stubs(self):
        spec = detect("Write a Python function ok(x)")
        for body in ["raise NotImplementedError", "raise NotImplementedError('todo')","return ..."]:
            self.assertTrue(spec.errors(f"def ok(x): {body}"))

    def test_async_and_no_imports(self):
        spec = detect("Write an async Python function fetch(key) without imports.")
        self.assertTrue(spec.errors("def fetch(key): return key"))
        self.assertTrue(spec.errors("async def fetch(key): import os; return key"))
        self.assertFalse(spec.errors("async def fetch(key): return key"))

    def test_never_evaluate_defaults(self):
        with patch("builtins.print") as probe:
            spec=detect("Create a Python function ping(msg=print('test'))")
            self.assertIsNone(spec.parameters)
            spec.errors("def ping(msg=print('test')): return msg")
            probe.assert_not_called()

    def test_bounded_correction(self):
        model = session("def scale(a, b): return a+b", "def scale(x, factor=2): return x*factor")
        result = solve("Implement Python function scale(x, factor=2)",session=model)
        self.assertEqual(result["calls"],2)
        self.assertTrue(result["format_valid"])
        self.assertIn("parameter names",model.ask.call_args.args[0])
