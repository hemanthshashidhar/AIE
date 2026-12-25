import unittest
from python_check import detect, FunctionRequest
from unittest.mock import patch


class StaticChecks(unittest.TestCase):
    def test_detect(self):
        self.assertEqual(detect("Write a Python function named total").name,"total")
        self.assertEqual(detect("Implement Python function foo(x)").name,"foo")
        self.assertIsNone(detect("Explain a Python function."))
        self.assertIsNone(detect("Write a Python function and explain it"))

    def test_structure(self):
        spec=FunctionRequest("solve")
        for answer in ["def solve(x):\n    return x",
                       "```python\nasync def solve(): return 2\n```"]:
            self.assertFalse(spec.errors(answer))
        for answer in ["def solve(x):\n  pass","def solve(): ...","def other(): return 1",
                       "def solve(x) return x","return 5","x=2","def solve(): 'doc'"]:
            self.assertTrue(spec.errors(answer))

    def test_never_calls_function(self):
        with patch("builtins.print") as probe:
            self.assertFalse(FunctionRequest("ok").errors("print('probe')\ndef ok(): return 1"))
            probe.assert_not_called()

    def test_size(self):
        self.assertTrue(FunctionRequest(None).errors("#"*13000))

    def test_feedback_repair(self):
        from engine import solve
        from test_policy import session
        s=session("def wrong(): return 0", "def total(xs): return sum(xs)")
        r=solve("Write a Python function named `total` to sum a list",session=s)
        self.assertEqual(r["route"],"Python repair")
        self.assertTrue(r["format_valid"])
        self.assertIn("named total",s.ask.call_args.args[0])
        self.assertEqual(r["calls"],2)

    def test_no_overrun(self):
        from engine import solve
        from test_policy import session
        s=session("invalid", "extra")
        r=solve("Implement a Python function foo(x)",session=s,max_calls=1)
        self.assertFalse(r["format_valid"])
        self.assertEqual(r["calls"],1)
