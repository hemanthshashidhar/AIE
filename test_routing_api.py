import json
import re
import tempfile
import unittest

import httpx
from fastapi.testclient import TestClient

from benchmark import benchmark
from gateway import Session
from reconcile import reconcile
from start import app_for
from test_router import sample


class RoutingAPI(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app_for())
        self.addCleanup(self.client.close)
        page = self.client.get("/").text
        self.assertIn('id="compareRoutes"', page)
        self.assertEqual(self.client.post("/routing", json={}).status_code, 403)
        self.client.headers["x-aie"] = re.search('"X-AIE":"([^"]+)"', page)[1]

    def test_generated_manifests(self):
        def respond(req):
            model = json.loads(req.content)["model"]
            return httpx.Response(200, json={"model": model, "provider": "local",
                "usage": {"cost": 0, "total_tokens": 5},
                "choices": [{"message": {"content": "ungraded dummy"}}]})

        runs = []
        with httpx.Client(transport=httpx.MockTransport(respond)) as c:
            for model in ["dev/a:free", "dev/b:free"]:
                with tempfile.TemporaryDirectory() as d:
                    session = Session(c, "fixture", model, d, 180, interval=0)
                    path = benchmark(session, "development")
                    self.assertEqual(reconcile(path)["calls"], session.count)
                    runs.append(json.loads(path.read_text()))
        response = self.client.post("/routing", json=dict(runs=runs, question="private input", max_calls=1))
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("private input", response.text)
        report = response.json()
        self.assertEqual(report["mode"], "synthetic")
        self.assertEqual(report["routed"]["tokens"], 150)
        self.assertEqual(report["preview"]["basis"], "global")

    def test_reject_bad_runs(self):
        for payload in [{}, dict(runs=[{}, None]), dict(runs=[sample("a"), sample("b")],
                                                        question="x" * 2001)]:
            self.assertEqual(self.client.post("/routing", json=payload).status_code, 400)
