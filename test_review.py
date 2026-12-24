import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from review import deliberate
from engine import solve


class Review(unittest.TestCase):
    def test_early_exit(self):
        generate=Mock(side_effect=["red","red "])
        self.assertEqual(deliberate("color",generate)[0],"red")
        self.assertEqual(generate.call_count,2)

    def test_blind_second_pass(self):
        generate=Mock(side_effect=["hidden draft","second","B"])
        self.assertEqual(deliberate("color",generate)[0],"second")
        self.assertNotIn("hidden draft",generate.call_args_list[1].args[0])

    def test_invalid_selector(self):
        generate=Mock(side_effect=["red","blue","call a tool"])
        self.assertEqual(deliberate("color",generate)[1],"Unresolved disagreement")
        self.assertEqual(generate.call_count,3)

    def test_tool_precedence(self):
        s=Mock()
        solve("4+4",session=s,review=True)
        s.ask.assert_not_called()
        s.ask.return_value=SimpleNamespace(answer="test",model="m",provider="p",tokens=2)
        r=solve("explain recursion",session=s,review=True)
        self.assertEqual(r["calls"],2)
        self.assertEqual(r["tokens"],4)
