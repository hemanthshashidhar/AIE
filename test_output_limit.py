from contextlib import redirect_stderr
import io
import json
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import httpx
from aie_sdk import Client
from benchmark import benchmark
from gateway import Session
from start import main
from tool_trial import run_trial


class OutputLimits(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = tmp.name
        self.payloads = []

        def fixture(request):
            self.payloads.append(json.loads(request.content))
            return httpx.Response(200, json={"model":"demo/a:free","provider":"test",
                "choices":[{"message":{"content":"partial"},"finish_reason":"length"}],
                "usage":{"cost":0,"total_tokens":100}})

        self.http = httpx.Client(transport=httpx.MockTransport(fixture))
        self.addCleanup(self.http.close)

    def adapter(self, **kwargs):
        return Session(self.http,"fixture","demo/a:free",self.directory,
                       interval=0,provider="test",**kwargs)

    def test_truncated_skips_context(self):
        s = self.adapter(output_tokens=512)
        client = Client(session=s,remember=True)
        r = client.ask("Explain bridges")
        self.assertEqual(r["calls"],1)
        self.assertTrue(r["usage"][0]["truncated"])
        self.assertIn("Output limit reached",r["check"])
        self.assertEqual(client.turns,0)
        self.assertEqual(self.payloads[0]["max_tokens"],512)
        self.assertTrue(json.loads(s.path.read_text().splitlines()[-1])["truncated"])

    def test_default(self):
        self.adapter().ask("short")
        self.assertEqual(self.payloads[0]["max_tokens"],128)

    def test_overrides_refused_in_benchmarks(self):
        s = self.adapter(output_tokens=256)
        with self.assertRaises(ValueError):
            benchmark(s, "smoke")
        with self.assertRaises(ValueError):
            run_trial(s)
        self.assertEqual(self.payloads,[])

    def test_range(self):
        for invalid in [True,2,1025,"256",None]:
            with self.assertRaises(ValueError):
                self.adapter(output_tokens=invalid)

    def test_cli_guards(self):
        for flags in ["--live --benchmark smoke --output-tokens 1024",
                      "--output-tokens 64","--live --output-tokens 1025"]:
            with patch("sys.argv",["start.py",*flags.split()]),patch("start.httpx.Client") as http, \
                    redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as error:
                main()
            self.assertEqual(error.exception.code,2)
            http.assert_not_called()
