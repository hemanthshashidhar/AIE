import json
import subprocess
import sys
import tempfile
import unittest

import httpx

from benchmark import benchmark
from gateway import Session
from reconcile import reconcile
from scorecard import scorecard


class Reconcile(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)

        def reply(request):
            return httpx.Response(200, json=dict(model="fake/a:free", provider="fake",
                choices=[dict(message=dict(content="5337945.9"))],
                usage=dict(total_tokens=9, cost=0)))

        with httpx.Client(transport=httpx.MockTransport(reply)) as client:
            session = Session(client, "fixture", "fake/a:free", tmp.name, interval=0)
            self.path = benchmark(session, "smoke")
            self.log = session.path
        self.events = self.log.read_text().splitlines(keepends=True)

    def test_smoke_cli(self):
        out = subprocess.check_output([sys.executable, "reconcile.py", self.path])
        self.assertEqual(json.loads(out), dict(mode="synthetic", split="smoke", jobs=4,
                         calls=5, tokens=45, matched=True, recorded_cost="0"))
        with self.assertRaises(ValueError):
            scorecard(json.loads(self.path.read_text()))

    def test_interrupted_reordered_extra(self):
        lines = self.events
        for contents in [lines[:-1], lines[2:]+lines[:2], lines+lines[:1],
                         ["".join(lines).rstrip()]]:
            self.log.write_text("".join(contents))
            with self.assertRaises(ValueError):
                reconcile(self.path)

    def test_usage_and_state_checks(self):
        for change in [dict(cost=None), dict(cost="0.001"), dict(state="failed"),
                       dict(attempt=True), dict(tokens=True)]:
            lines = self.events.copy()
            lines[1] = json.dumps(dict(json.loads(lines[1]), **change)) + "\n"
            self.log.write_text("".join(lines))
            with self.assertRaises(ValueError):
                reconcile(self.path)

    def test_equal_total_different_jobs(self):
        run = json.loads(self.path.read_text())
        run["rows"][0]["tokens"] += 1
        run["rows"][1]["tokens"] -= 1
        self.path.write_text(json.dumps(run))
        with self.assertRaisesRegex(ValueError, "token mismatch"):
            reconcile(self.path)

    def test_stale_summary(self):
        run = json.loads(self.path.read_text())
        run["summary"] = {}
        self.path.write_text(json.dumps(run))
        with self.assertRaisesRegex(ValueError, "Summary"):
            reconcile(self.path)
