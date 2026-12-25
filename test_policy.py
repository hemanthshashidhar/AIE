import re
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from fastapi.testclient import TestClient

from engine import solve
from policy import infer
from start import app_for


def session(*answers):
    s = Mock()
    s.remaining = len(answers)
    s.ask.side_effect = [SimpleNamespace(answer=a, tokens=2, model="test", provider="fake")
                         for a in answers]
    return s


class Policy(unittest.TestCase):
    def test_no_false_json_detection(self):
        self.assertIsNone(infer("Explain how JSON works."))

    def test_object_validation(self):
        spec = infer('Return a JSON object with keys "name", score, and user-id.')
        self.assertEqual(spec.keys, ("name", "score", "user-id"))
        self.assertFalse(spec.errors('{"name":"a","score":2,"user-id":3}'))
        for invalid in ["[]", "null", "{}", '{"a":0,"a":1}', '{"a":Infinity}', 'NaN']:
            self.assertTrue(spec.errors(invalid))

    def test_invalid_json(self):
        for text in ['{"a":1,"a":2}', '[NaN]', 'Infinity', 'prefix {}']:
            self.assertTrue(infer("Return JSON").errors(text))

    def test_early_exit(self):
        r = solve("Return JSON array.", session=session("[]", "invalid"), review=True)
        self.assertTrue(r["format_valid"])
        self.assertEqual(r["calls"], 1)

    def test_repair_and_revalidate(self):
        s = session('{"x":2}', '{"city":"Hubballi"}')
        r = solve("Return JSON with key city.", session=s)
        self.assertTrue(r["format_valid"])
        self.assertEqual(r["calls"], 2)
        self.assertIn("top-level keys: city", s.ask.call_args.args[0])

    def test_repair_fails(self):
        r = solve("Use exactly 2 bullet points.", session=session("oops", "- one", "third"))
        self.assertFalse(r["format_valid"])
        self.assertEqual(r["calls"], 2)

    def test_limit_enforced(self):
        for limit in range(5):
            for prompt in ["explain", "return JSON", "5+6", "exactly 3 bullets"]:
                s = session("draft", "answer", "other", "B")
                r = solve(prompt, session=s, max_calls=limit, compare=True, review=True)
                self.assertLessEqual(r["calls"], limit)
                self.assertEqual(r["calls"], s.ask.call_count)

    def test_preserve_last_call(self):
        r = solve("Use at most 2 words", session=session("one two three"), compare=True)
        self.assertIsNone(r["raw"])
        self.assertFalse(r["format_valid"])

    def test_http_limit(self):
        s = session("unused")
        with TestClient(app_for(s)) as client:
            token = re.search('"X-AIE":"([^"]+)"',client.get("/").text)[1]
            client.headers.update({"x-aie":token})
            for bad in [True, -1, 5, "2"]:
                self.assertEqual(client.post("/ask",json={"question":"hello","max_calls":bad}).status_code,422)
            self.assertEqual(client.post("/ask",json={"question":"hello","max_calls":0}).json()["calls"],0)
        s.ask.assert_not_called()

    def test_valid_bullet_and_word_contract(self):
        spec = infer("Give exactly 2 bullet points in at most 6 words.")
        self.assertFalse(spec.errors("- one item\n- another item"))
        self.assertTrue(spec.errors("- one extra item\n- another item"))

    def test_no_model_when_cap_zero(self):
        s = session("extra")
        result = solve("what is 9*7", session=s, compare=True, max_calls=0)
        self.assertEqual(result["answer"], "63")
        s.ask.assert_not_called()
