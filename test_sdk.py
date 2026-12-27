from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import httpx

from aie_sdk import Client, openrouter
from test_policy import session


class SDK(unittest.TestCase):
    def test_standard_library(self):
        script = ("from aie_sdk import Client; c=Client(); "
                  "print(c.ask('100 cm in m')['answer'], c.ask('hello')['calls'])")
        out = subprocess.check_output([sys.executable, "-S", "-c", script], text=True)
        self.assertEqual(out.strip(), "1 m 0")

    def test_isolated_context(self):
        model = session(*["ok"]*15)
        one, two = Client(session=model, remember=True), Client(session=model, remember=True)
        for i in range(10):
            one.ask(f"topic {i}")
        self.assertEqual(one.turns, 8)
        self.assertEqual(two.ask("new")["context_positions"], [])
        self.assertNotIn("topic",model.ask.call_args.args[0])
        one.clear()
        self.assertEqual(one.ask("fresh")["context_positions"], [])
        self.assertEqual(two.turns, 1)
        one.close()
        self.assertEqual(one.turns, 0)
        with self.assertRaises(RuntimeError):
            one.ask("closed")

    def test_local_only(self):
        model = session("ok")
        c = Client(session=model, remember=True)
        self.assertEqual(c.ask("pilot?", notes="pilot secret")["calls"], 0)
        self.assertEqual(c.ask("average score", table="score\n4\n6")["calls"], 0)
        self.assertEqual(c.ask("General question", max_calls=0, compare=True)["calls"], 0)
        self.assertEqual(c.turns, 0)
        model.ask.assert_not_called()
        c.ask("General question")
        self.assertNotIn("secret", model.ask.call_args.args[0])

    def test_concurrent_client_state(self):
        model = session(*["hello"]*10)
        c = Client(session=model, remember=True)
        with ThreadPoolExecutor(max_workers=4) as pool:
            answers = list(pool.map(c.ask, ["hi"]*10))
        self.assertEqual(c.turns, 8)
        self.assertEqual(sum(r["calls"] for r in answers), 10)
        self.assertEqual(sum(not r["context_positions"] for r in answers), 1)

    def test_no_truthy_consent(self):
        model = session("ok")
        for bad in [{"share":"false"}, {"review":1}, {"compare":"no"}, {"max_calls":True}]:
            with self.assertRaises(ValueError):
                Client(session=model).ask("question", notes="question private", **bad)
        model.ask.assert_not_called()

    def test_factory(self):
        payloads = []
        def handler(request):
            payloads.append(json.loads(request.content))
            return httpx.Response(200, json={"model":"demo/s:free","provider":"mock",
                "usage":{"cost":0,"total_tokens":7},"choices":[{"message":{"content":"done"}}]})
        http = httpx.Client(transport=httpx.MockTransport(handler))
        with TemporaryDirectory() as tmp, patch("httpx.Client",return_value=http):
            with openrouter(api_key="fake", model="demo/s:free", provider="mock",
                            max_requests=1, directory=tmp, remember=True) as c:
                self.assertEqual(c.ask("my private question")["answer"], "done")
                self.assertEqual(c.ask("another question")["calls"], 0)
                self.assertEqual(c.turns,1)
            self.assertTrue(http.is_closed)
            self.assertEqual(c.turns,0)
            self.assertEqual(len(payloads),1)
            self.assertEqual(payloads[0]["provider"]["only"],["mock"])
            log = next(Path(tmp).glob("*.jsonl")).read_text()
            self.assertNotIn("my private question",log)
            self.assertNotIn("fake",log)

    def test_invalid_remote_options(self):
        base = dict(api_key="fake", model="demo/s:free", provider="mock", max_requests=1)
        for bad in [dict(model="demo/paid"), dict(provider=""), dict(max_requests=13)]:
            with self.assertRaises(ValueError), openrouter(**dict(base, **bad)):
                self.fail("Unexpected client")

    def test_undo_affects_only_remembered_history(self):
        model = session("first", "wrong", "third")
        c = Client(session=model,remember=True)
        self.assertIsNone(c.undo())
        c.ask("Mysuru")
        c.ask("SECRET")
        c.ask("2+2")
        self.assertEqual(c.undo(), "SECRET")
        self.assertEqual(c.turns,1)
        self.assertEqual(model.ask.call_count,2)
        c.ask("follow up")
        self.assertNotIn("SECRET",model.ask.call_args.args[0])
        self.assertIn("Mysuru",model.ask.call_args.args[0])
        self.assertEqual(c.undo(), "follow up")
        self.assertEqual(c.undo(), "Mysuru")
        self.assertIsNone(c.undo())
        c.close()
        with self.assertRaises(RuntimeError):
            c.undo()
