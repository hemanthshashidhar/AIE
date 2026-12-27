import json
import subprocess
import sys
import tempfile
import unittest

import httpx
from benchmark import benchmark
from gateway import Session
from scorecard import development_cases, scorecard
from paired import plan


def fixture(split="pilot"):
    design = plan(development_cases(split))
    rows = [dict(j, model="local",provider="fixture",tokens=20,seconds=1.25,cost="0",
                 calls=2 if j["arm"]=="fixed" else 1, result="wrong") for j in design["jobs"]]
    return dict(mode="synthetic", temperature=0, max_tokens=128, split=split, halt=None, rows=rows, planned=len(rows),
                model="local",provider="fixture",cases_sha256=design["cases_sha256"],seed=24)


class Scorecard(unittest.TestCase):
    def test_compact(self):
        m=fixture()
        for row in m["rows"]:
            if (row["id"],row["arm"]) in {("D01","prompt"),("D07","raw")}:
                row["result"]="correct"
        result=scorecard(m)
        self.assertNotIn("leave_one_out",result)
        self.assertEqual(result["strategies"]["prompt"]["wins"],["D01"])
        self.assertEqual(result["strategies"]["prompt"]["losses"],["D07"])
        self.assertEqual(result["strategies"]["fixed"]["calls"],12)

    def test_no_leakage(self):
        m=fixture("development")
        for r in m["rows"]:
            if r["id"]=="D01" and r["arm"]=="fixed":
                r["result"]="correct"
        result=scorecard(m)
        self.assertEqual(result["candidate_by_category"]["math"],"fixed")
        self.assertEqual(result["leave_one_out"]["by_category"]["correct"],0)

    def test_routing(self):
        m=fixture("development")
        for r in m["rows"]:
            n=int(r["id"][1:])
            if r["arm"]==("prompt" if n<=10 else "selective" if n<=20 else "raw"):
                r["result"]="correct"
        report=scorecard(m)["leave_one_out"]
        self.assertEqual(report["by_category"]["correct"],30)
        self.assertEqual(report["global_choice"]["correct"],0)

    def test_refuse_unmatched(self):
        for field,bad in [("split","heldout"),("halt","failed"),("planned",999),("seed",22),
                          ("mode","test"),("cases_sha256","old")]:
            with self.assertRaises(ValueError):
                scorecard(dict(fixture(),**{field:bad}))
        for key,bad in [("cost","0.1"),("seconds",float("nan")),("provider","different"),
                        ("tokens",-1),("result","ignored"),("id","H01"),("calls",4)]:
            m=fixture()
            m["rows"][0][key]=bad
            with self.assertRaises(ValueError):
                scorecard(m)

    def test_end_to_end(self):
        def respond(req):
            return httpx.Response(200,json={"model":"dev/m:free","provider":"local",
                "usage":{"cost":0,"total_tokens":5},"choices":[{"message":{"content":"not a number"}}]})
        with tempfile.TemporaryDirectory() as d, httpx.Client(transport=httpx.MockTransport(respond)) as c:
            s=Session(c,"fixture","dev/m:free",d,36,interval=0)
            path=benchmark(s,"pilot")
            result=scorecard(json.loads(path.read_text()))
            self.assertEqual(result["mode"],"synthetic")
            self.assertLessEqual(s.count,36)
            self.assertEqual(sum(r["calls"] for r in result["strategies"].values()),s.count)
            out=subprocess.check_output([sys.executable,"start.py","--report",str(path)],text=True)
            self.assertEqual(json.loads(out),result)

    def test_local_api(self):
        import re
        from start import app_for
        from fastapi.testclient import TestClient
        with TestClient(app_for()) as client:
            token = re.search('"X-AIE":"([^"]+)"',client.get("/").text)[1]
            self.assertEqual(client.post("/scorecard",json=fixture()).status_code,403)
            client.headers.update({"x-aie":token})
            self.assertEqual(client.post("/scorecard",json=fixture()).json(),scorecard(fixture()))
            self.assertEqual(client.post("/scorecard",json={"split":"heldout"}).status_code,400)

    def test_metadata_and_totals(self):
        for change in [dict(temperature=False),dict(max_tokens=256),dict(temperature=0.5),
                       dict(seed=24.0),dict(planned=24.0),dict(summary={})]:
            with self.assertRaises(ValueError):
                scorecard(dict(fixture(), **change))
