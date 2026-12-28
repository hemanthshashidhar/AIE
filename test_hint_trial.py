from copy import deepcopy
import hashlib
import json
from tempfile import TemporaryDirectory
import unittest

import httpx

from gateway import Halt, Session
from hint_design import cases, design
from hint_trial import read_report, report, run_hints


class GuidanceTrial(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.jobs = design()
        self.sent = []
        self.fail_at = None
        self.provider = "fake"
        keys = {k:v for k, _, _, v in cases()}

        def respond(request):
            payload = json.loads(request.content)
            job = self.jobs[len(self.sent)]
            self.sent.append(payload)
            if len(self.sent) == self.fail_at:
                return httpx.Response(429)
            label = keys[job["id"]]
            if (job["arm"], job["id"]) in (("guided","H01"), ("standard","H02")):
                label = "DO NOT SAVE"
            reason = "length" if job["arm"] == "raw" and job["id"] == "H03" else "stop"
            return httpx.Response(200, json=dict(model="demo/model",provider=self.provider,
                usage=dict(cost=0,total_tokens=len(self.sent)),
                choices=[dict(message=dict(content=label),finish_reason=reason)]))

        http = httpx.Client(transport=httpx.MockTransport(respond))
        self.addCleanup(http.close)
        self.session = Session(http, "fixture", "demo/model:free", tmp.name, limit=21,
                               provider="fake", interval=0)

    def test_accounted_and_redacted(self):
        path = run_hints(self.session)
        result = read_report(path)
        self.assertEqual(result["mode"], "synthetic")
        self.assertEqual(result["actual"]["tokens"], 231)
        self.assertEqual(result["actual"]["calls"], 21)
        self.assertEqual(result["arms"]["raw"]["truncated"], 1)
        self.assertEqual(result["arms"]["guided"]["invalid"], 1)
        self.assertEqual(result["paired"]["guided_vs_standard"],
                         dict(wins=["H02"], losses=["H01"], ties=5))
        for arm in result["arms"].values():
            self.assertEqual(arm["correct"], 6)
        stored = path.read_text() + self.session.path.read_text()
        self.assertNotIn("DO NOT SAVE", stored)
        for payload, job in zip(self.sent, self.jobs, strict=True):
            self.assertNotIn(job["prompt"], stored)
            self.assertEqual(payload["messages"], [dict(role="user", content=job["prompt"])])
            self.assertEqual(payload["provider"]["only"], ["fake"])
            self.assertEqual(payload["max_tokens"], 128)
            self.assertEqual(payload["temperature"], 0)

    def test_reject_before_attempt(self):
        for key, value in [("reviewer","demo/b:free"), ("limit",20), ("provider",None),
                           ("output_tokens",256), ("count",1)]:
            original = getattr(self.session,key)
            setattr(self.session,key,value)
            with self.assertRaises(ValueError):
                run_hints(self.session)
            setattr(self.session,key,original)
        self.assertEqual(self.sent, [])

    def test_no_partial_score(self):
        self.fail_at = 3
        with self.assertRaises(Halt):
            run_hints(self.session)
        self.assertEqual(len(self.sent), 3)
        path = self.session.path.with_suffix(".json")
        self.assertEqual(len(json.loads(path.read_text())["rows"]), 2)
        with self.assertRaises(ValueError):
            read_report(path)

    def test_provider_mismatch_stops_immediately(self):
        self.provider = "other"
        with self.assertRaises(ValueError):
            run_hints(self.session)
        self.assertEqual(len(self.sent), 1)

    def test_mutations(self):
        path = run_hints(self.session)
        original = json.loads(path.read_text())
        journal = self.session.path.read_bytes()
        for key, value in [("temperature",1),("max_tokens",256),("halt","incomplete"),
                           ("design_sha256","bad"),("cases_sha256","wrong"),("rows",[])]:
            with self.assertRaises(ValueError):
                report(dict(original, **{key:value}), journal)
        for key, value in [("id","H02"),("arm","other"),("provider","unknown"),
                           ("choice","D"),("tokens",True),("tokens",2),("calls",2),
                           ("seconds",float("nan")),("choice","truncated")]:
            run = deepcopy(original)
            run["rows"][0][key] = value
            with self.assertRaises(ValueError):
                report(run, journal)
        with self.assertRaises(ValueError):
            report(original, journal+b" ")
        short = journal.splitlines(keepends=True)[:-2]
        partial = b"".join(short)
        with self.assertRaises(ValueError):
            report(dict(original, journal_sha256=hashlib.sha256(partial).hexdigest()), partial)
        path.write_text('{"mode":"observed",' + path.read_text()[1:])
        with self.assertRaises(ValueError):
            read_report(path)

    def test_local_dashboard_endpoint(self):
        from fastapi.testclient import TestClient
        import re
        from start import app_for
        path = run_hints(self.session)
        payload = dict(manifest=path.read_text(), journal=self.session.path.read_bytes().decode())
        with TestClient(app_for()) as client:
            self.assertEqual(client.post("/hint-report", json=payload).status_code, 403)
            client.headers["x-aie"] = re.search('"X-AIE":"([^"]+)"', client.get("/").text)[1]
            self.assertEqual(client.post("/hint-report", json=payload).json(), read_report(path))
            for bad in (dict(manifest="PRIVATE"), dict(journal="PRIVATE"),
                        dict(manifest=None), dict(manifest="a"*200001), dict(journal="a"*400001)):
                res = client.post("/hint-report", json=dict(payload, **bad))
                self.assertEqual(res.status_code, 400)
                self.assertNotIn("PRIVATE", res.text)
