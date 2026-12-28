import json
import tempfile
from unittest import TestCase

import httpx

from gateway import Halt, Session
from ledger import usage
from replay import event, replay


class ProviderErrors(TestCase):
    def stopped(self, response):
        with tempfile.TemporaryDirectory() as d, httpx.Client(
                transport=httpx.MockTransport(lambda request: response)) as http:
            session = Session(http,"fixture","demo/a:free",d,interval=0)
            for _ in range(2):
                with self.assertRaises(Halt):
                    session.ask("PRIVATE")
            self.assertEqual(session.count,1)
            self.assertEqual(session.remaining,0)
            self.assertNotIn("PRIVATE", session.path.read_text())
            return usage(session.path)

    def test_partial_error(self):
        for change in [dict(error={"message":"PRIVATE"}), dict(finish_reason="error"),
                       dict(finish_reason="content_filter"), dict(finish_reason="tool_calls"),
                       dict(message=dict(content="PRIVATE",tool_calls=[{}]))]:
            payload = event("PRIVATE","0")
            payload["model"] = "demo/a:free"
            payload["choices"][0].update(change)
            info=self.stopped(httpx.Response(200,json=payload))
            self.assertEqual(info["failed"],[1])
            self.assertEqual(info["total_tokens"],20)
            self.assertEqual(info["total_cost_usd"],"0")

    def test_error_with_known_usage(self):
        data=dict(error="PRIVATE",usage=dict(total_tokens=6,cost=0.0004))
        report = self.stopped(httpx.Response(503,json=data))
        self.assertEqual(report["total_cost_usd"],"0.0004")
        self.assertEqual(report["total_tokens"],6)
        self.assertEqual(report["charged"],[1])

    def test_error_with_unknown_cost(self):
        response=httpx.Response(200,json={"usage":{"total_tokens":5},"error":"PRIVATE"})
        report=self.stopped(response)
        self.assertIsNone(report["total_cost_usd"])
        self.assertEqual(report["total_tokens"],5)

    def test_duplicate_usage_fields(self):
        body = b'{"usage":{"cost":1,"cost":0,"total_tokens":40}}'
        report = self.stopped(httpx.Response(200,content=body))
        self.assertIsNone(report["total_tokens"])
        self.assertIsNone(report["total_cost_usd"])

    def test_replay_known_tokens(self):
        payload = event("PRIVATE")
        payload["error"] = {"message":"unavailable"}
        report = replay([payload],1)
        self.assertNotIn("PRIVATE",json.dumps(report))
        self.assertEqual(report["rows"][0]["tokens"],20)
        self.assertEqual(report["rows"][0]["result"],"malformed")
