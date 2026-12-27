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
                             ("heldout",(450,540)),("tools",(12,12))]:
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
