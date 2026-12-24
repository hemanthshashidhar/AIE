import json
import re
import tempfile
import unittest
from pathlib import Path
import httpx
from fastapi.testclient import TestClient
from benchmark import benchmark
from engine import calculate, solve
from gateway import Halt, Session, append, audit, discover
from start import app_for


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.payloads = []
        self.response = dict(model="fake/a:free", provider="Fake", usage=dict(total_tokens=9,cost=0),
                             choices=[dict(message=dict(content="5337945.9"))])
        def serve(req):
            self.payloads.append(json.loads(req.content))
            return httpx.Response(200, json=self.response)
        self.client = httpx.Client(transport=httpx.MockTransport(serve))
        self.addCleanup(self.client.close)
        self.s = Session(self.client,"private-secret","fake/a:free",tmp.name, interval=0)

    def test_math(self):
        self.assertEqual(calculate("17.5% of 847293 × 36"), "5337945.9")
        self.assertEqual(calculate("0.1+0.2"), "0.3")
        self.assertEqual(calculate("-(1+2)/4"), "-0.75")
        for q in ("10 ** 10000", "1/0", "2/3", "open('x')", "1+"*100+"2"):
            self.assertIsNone(calculate(q))

    def test_compare(self):
        result = solve("4*4", session=self.s, compare=True)
        self.assertEqual(result["answer"], "16")
        self.assertEqual(result["calls"], 1)
        self.assertEqual(self.payloads[0]["provider"]["max_price"],dict(request=0,prompt=0,completion=0))

    def test_notes_private(self):
        solve("tickets?", "tickets PRIVATE", self.s)
        self.assertNotIn("PRIVATE", str(self.payloads))
        solve("tickets?", "tickets PRIVATE", self.s, share=True)
        self.assertIn("PRIVATE", str(self.payloads))
        self.assertNotIn("PRIVATE", self.s.path.read_text())
        self.assertNotIn("private-secret", self.s.path.read_text())

    def test_http(self):
        with TestClient(app_for()) as client:
            doc = client.get("/").text
            token = re.search('"X-AIE":"([^"]+)"',doc)[1]
            q = dict(question="5+7")
            self.assertEqual(client.post("/ask",json=q).status_code,403)
            res = client.post("/ask",json=q,headers={"x-aie":token})
            self.assertEqual(res.json()["answer"],"12")

    def test_charge_stops(self):
        self.response["usage"]["cost"]=0.1
        for _ in range(2):
            with self.assertRaises(Halt):
                self.s.ask("q")
        self.assertEqual(len(self.payloads),1)
        self.assertIn('"0.1"',self.s.path.read_text())

    def test_unknown_stops(self):
        del self.response["usage"]["cost"]
        with self.assertRaises(Halt):
            benchmark(self.s, "smoke")
        self.assertEqual(json.loads(self.s.path.with_suffix(".json").read_text())["halt"],"incomplete")
        self.assertTrue(self.s.stopped)
        self.assertEqual(audit(self.s.path)["unknown_cost"],[1])

    def test_interrupted(self):
        append(self.s.path,dict(attempt=1,state="started"))
        self.assertEqual(audit(self.s.path)["unresolved"],[1])

    def test_paid_refused(self):
        with self.assertRaises(ValueError):
            Session(self.client,"key","fake/paid",self.directory)

    def test_routing_drift(self):
        self.s.ask("x")
        self.response["provider"]="other"
        with self.assertRaises(Halt):
            self.s.ask("y")

    def test_discovery(self):
        with httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(
                200,json={"data":[{"id":"fake/paid"},{"id":"fake/a:free"}]}))) as client:
            self.assertEqual(discover(client),["fake/a:free"])

    def test_smoke(self):
        m=json.loads(benchmark(self.s,"smoke").read_text())
        self.assertEqual(len(m["rows"]),4)
        self.assertEqual(m["mode"],"synthetic")
        self.assertEqual(audit(self.s.path),dict(closed=5,unresolved=[],failed=[],unknown_cost=[]))
        self.assertNotIn("5337945.9",json.dumps(m))

    def test_development_pipeline(self):
        session = Session(self.client, "local-test", "fake/a:free", self.directory,
                          limit=180, provider="fake", interval=0)
        m = json.loads(benchmark(session, "development").read_text())
        self.assertEqual(len(m["rows"]), 120)
        self.assertEqual(sum(row["calls"] for row in m["rows"]),session.count)
        self.assertEqual(self.payloads[0]["provider"]["only"],["fake"])
        self.assertIsNone(m["halt"])

    def test_no_auto_retry(self):
        self.s.limit = 1
        self.s.ask("first")
        with self.assertRaises(Halt):
            self.s.ask("second")
        self.assertEqual(len(self.payloads), 1)

    def test_truncated(self):
        self.s.path.write_text('{"state":"started"')
        with self.assertRaises(ValueError):
            audit(self.s.path)
