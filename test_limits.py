from contextlib import redirect_stderr
from getpass import GetPassWarning
import io
import re
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from limits import preview
from start import app_for, main


class Limits(unittest.TestCase):
    def test_plan(self):
        for name, counts in [("smoke",(5,6)),("pilot",(30,36)),("development",(150,180)),
                             ("heldout",(450,540)),("tools",(12,12)), ("hints",(21,21))]:
            report = preview(name, counts[1])
            self.assertEqual(report["minimum_for_completion"], counts[0])
            self.assertEqual(report["maximum_attempts"], counts[1])
            self.assertTrue(report["fits_cap"])
            self.assertFalse(preview(name,counts[1]-1)["fits_cap"])
        for cap in [True, 0, 541, 0.5]:
            with self.assertRaises(ValueError):
                preview("pilot",cap)

    def test_invalid_actions_before_network(self):
        for flags in ["--li", "--wi", "--live --benchmark pilot --request-cap 35",
                      "--live --ask hi --benchmark smoke","--live --benchmark tools --compare",
                      "--live --report missing", "--live --ask hi --request-cap 0"]:
            with self.subTest(flags=flags), patch("sys.argv", ["start.py", *flags.split()]), \
                    patch("start.httpx.Client") as http, redirect_stderr(io.StringIO()), \
                    self.assertRaises(SystemExit) as error:
                main()
            self.assertEqual(error.exception.code, 2)
            http.assert_not_called()

    def test_hidden_input_unavailable(self):
        with patch("sys.argv",["start.py","--live","--ask","hi","--model","m/x:free"]), \
                patch("start.os.getenv",return_value=None), patch("start.httpx.Client") as http, \
                patch("start.getpass",side_effect=GetPassWarning()), redirect_stderr(io.StringIO()), \
                self.assertRaises(SystemExit):
            main()
        http.return_value.__enter__.return_value.post.assert_not_called()

    def test_http_consent(self):
        with TestClient(app_for()) as client:
            client.headers["x-aie"] = re.search('"X-AIE":"([^"]+)"',client.get("/").text)[1]
            for option in ["web","share","review","recall","compare"]:
                response = client.post("/ask",json={"question":"1+1",option:"true"})
                self.assertEqual(response.status_code,422)

    def test_e03_preflight(self):
        from hint_design import design
        plan = preview("hints", 21)
        self.assertTrue(plan["pinned_route_required"])
        self.assertEqual(plan["jobs"], len(design()))
        self.assertEqual(plan["requests_sent"], 0)
        for flags in ("", "--live", "--live --model demo/m:free", "--live --provider test",
                      "--live --provider test --model demo/m:free --request-cap 20",
                      "--live --provider test --model demo/m:free --review",
                      "--live --provider test --model demo/m:free --no-task-hints"):
            args = ["start.py", "--benchmark", "hints", *flags.split()]
            with patch("sys.argv",args), patch("start.httpx.Client") as client, \
                    redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main()
            client.assert_not_called()

    def test_hints_dispatch_with_mock_transport(self):
        from contextlib import redirect_stdout
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from gateway import Session
        import httpx
        import json

        def reply(request):
            return httpx.Response(200,json={"model":"demo/m","provider":"test",
                "usage":{"cost":0,"total_tokens":2},"choices":[{"message":{"content":"B"}}]})

        def create(client,key,model,directory,limit,provider,**kwargs):
            self.assertEqual(limit, 21)
            return Session(client,key,model,tmp,limit,provider,interval=0,**kwargs)

        args = ["start.py","--live","--model","demo/m:free","--provider","test",
                "--benchmark","hints","--request-cap","21"]
        http = httpx.Client(transport=httpx.MockTransport(reply))
        output = io.StringIO()
        with TemporaryDirectory() as tmp, patch("sys.argv",args), patch("start.Session",create), \
                patch("start.httpx.Client",return_value=http), patch("start.os.getenv",return_value="fixture"), \
                redirect_stdout(output), redirect_stderr(io.StringIO()):
            main()
            self.assertEqual(len(list(Path(tmp).glob("*.json"))), 1)
        result = json.loads(output.getvalue().split("\n",1)[1])
        self.assertEqual(result["actual"]["tokens"],42)
        self.assertEqual(result["mode"],"synthetic")
