import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import httpx

from gateway import Halt, Session
from tool_trial import CONTRACT, cases, preflight, run_trial, summarize_trial


class ToolTrial(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.payloads = []
        self.responses = [c[3] for c in cases()]

        def reply(request):
            index = len(self.payloads)
            self.payloads.append(json.loads(request.content))
            if self.responses[index] is None:
                return httpx.Response(429)
            return httpx.Response(200, json={"model":"fixture/m", "provider":"fixture",
                "usage":{"cost":0,"total_tokens":index+1},
                "choices":[{"message":{"content":self.responses[index]}}]})

        client = httpx.Client(transport=httpx.MockTransport(reply))
        self.addCleanup(client.close)
        self.s = Session(client, "dummy", "fixture/m:free", temp.name,
                         limit=12, interval=0, provider="fixture")

    def test_keys_and_local_preflight(self):
        # Independent calculations for the frozen scalar keys.
        from decimal import Decimal
        expected = [101*9-13, (11+13)/2, (24*60+64)-(22*60+37), 1968*7/8,
                    296/1000, 22/4, 264, 1840/16, 41//6, 29+8, 95-10, 36*100/240]
        self.assertEqual([Decimal(c[3]) for c in cases()], list(map(lambda n:Decimal(str(n)),expected)))
        result = preflight()
        self.assertEqual(result["local_errors"], [])
        self.assertEqual(len(result["selected"]), 8)
        self.assertEqual(result["fallback"], ["T09","T10","T11","T12"])
        self.assertEqual(self.payloads, [])

    def test_paired_accounting_and_redaction(self):
        self.responses[0] = "DO NOT STORE"
        self.responses[-1] = "incorrect"
        path = run_trial(self.s)
        self.assertEqual(len(self.payloads), 12)
        for payload, case in zip(self.payloads, cases(), strict=True):
            self.assertEqual(payload["messages"], [{"role":"user", "content":case[2]+CONTRACT}])
        saved = path.read_text() + self.s.path.read_text()
        for private in ["DO NOT STORE", "dummy", cases()[0][2]]:
            self.assertNotIn(private, saved)
        report = summarize_trial(path)
        self.assertEqual(report["mode"], "synthetic")
        self.assertEqual(report["overall"]["wins"], ["T01"])
        self.assertEqual(report["overall"]["raw_correct"], 10)
        self.assertEqual(report["overall"]["tool_first_correct"], 11)
        self.assertEqual(report["overall"]["projected_calls"], 4)
        self.assertEqual(report["overall"]["projected_tokens"], 42)
        self.assertEqual(report["actual"]["tokens"], 78)
        self.assertEqual(report["actual"]["calls"], 12)
        self.assertEqual(sum(v["total"] for v in report["families"].values()), 12)
        self.assertEqual(report, json.loads(subprocess.check_output([sys.executable,"tool_trial.py",path])))

    def test_stopped_run_no_score(self):
        self.responses[2] = None
        with self.assertRaises(Halt):
            run_trial(self.s)
        self.assertEqual(len(self.payloads),3)
        path = self.s.path.with_suffix(".json")
        self.assertEqual(len(json.loads(path.read_text())["rows"]),2)
        with self.assertRaises(ValueError):
            summarize_trial(path)

    def test_regressions_and_tied_errors(self):
        self.responses[1] = "wrong"
        with patch("tool_trial.local_choice", return_value=("Calculator", "-888", 0)):
            report = summarize_trial(run_trial(self.s))["overall"]
        self.assertEqual(len(report["losses"]), 11)
        self.assertEqual(report["ties"], 1)
        self.assertEqual(len(report["local_errors"]), 12)

    def test_refuse_mutations(self):
        path = run_trial(self.s)
        original = path.read_text()
        for key, value in [("calls",2),("cost","0.1"),("provider","different"),("tokens",45),
                           ("local_ok",False),("seconds", -1),("id","T02"),("raw_ok",1)]:
            with self.subTest(key=key):
                data = json.loads(original)
                data["rows"][0][key] = value
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    summarize_trial(path)
        path.write_text(original)
        self.s.path.write_text("")
        with self.assertRaises(ValueError):
            summarize_trial(path)

    def test_no_implicit_model_or_partial_capacity(self):
        self.s.limit = 11
        with self.assertRaises(ValueError):
            run_trial(self.s)
        self.assertFalse(self.payloads)
        for flags in [[],["--live"]]:
            result = subprocess.run([sys.executable,"start.py","--benchmark","tools",*flags],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)

    def test_local_report_endpoint(self):
        import re
        from fastapi.testclient import TestClient
        from start import app_for
        path = run_trial(self.s)
        payload = dict(manifest=json.loads(path.read_text()),journal=self.s.path.read_bytes().decode())
        with TestClient(app_for()) as client:
            self.assertEqual(client.post("/tool-report",json=payload).status_code,403)
            client.headers["x-aie"] = re.search('"X-AIE":"([^"]+)"',client.get("/").text)[1]
            self.assertEqual(client.post("/tool-report",json=payload).json(), summarize_trial(path))
            for journal in [payload["journal"]+" ",None, str(self.s.path),"A"*200001]:
                result = client.post("/tool-report",json=dict(payload,journal=journal))
                self.assertEqual(result.status_code,400)
                self.assertNotIn(str(self.s.path),result.text)

    def test_equal_usage_different_journal(self):
        path = run_trial(self.s)
        lines = self.s.path.read_text().splitlines()
        start = json.loads(lines[0])
        start["utc"] = "2000-01-01T00:00:00Z"
        lines[0] = json.dumps(start)
        self.s.path.write_text("\n".join(lines)+"\n")
        with self.assertRaisesRegex(ValueError, "Journal does not match"):
            summarize_trial(path)
