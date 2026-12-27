from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch
from types import SimpleNamespace

from start import main


class DeferredCLI(TestCase):
    def invoke(self,*flags):
        out, err = StringIO(), StringIO()
        with patch("sys.argv",["start.py","--live",*flags]), redirect_stdout(out), redirect_stderr(err):
            main()
        return json.loads(out.getvalue()), err.getvalue()

    def test_local_question_never_opens_transport_or_secret(self):
        with patch("start.httpx.Client") as client, patch("start.os.getenv") as env, \
                patch("start.getpass") as prompt, patch("start.discover") as discover:
            for q in ["2+2", "5 miles in km", "Solve 2x=6", "Summarize this",
                      "calc: total=3*4", "fields: venue"]:
                result, err = self.invoke("--ask",q)
                self.assertEqual(result["calls"],0)
                self.assertEqual(err,"")
            for fn in [client,env,prompt,discover]:
                fn.assert_not_called()

    def test_remote_session_reused_clean_output(self):
        model = Mock(remaining=12,path=Path("fixture.jsonl"))
        model.ask_role.side_effect = [SimpleNamespace(answer=a, model="fixture",provider="p",tokens=1)
                                      for a in ["bad",'{"code":"x"}']]
        with patch("start.httpx.Client") as http, patch("start.os.getenv",return_value="fake"), \
                patch("start.Session",return_value=model) as session:
            result, err = self.invoke("--model","demo/m:free","--ask","Return JSON with key code.")
            self.assertEqual(result["calls"],2)
            self.assertIn("Attempt log",err)
            self.assertNotIn("fake",err)
            session.assert_called_once()
            http.return_value.__exit__.assert_called_once()

    def test_comparison_is_explicit(self):
        model = Mock(remaining=12,path=Path("fixture.jsonl"))
        model.ask_role.return_value=SimpleNamespace(answer="raw", model="fixture",provider="p",tokens=2)
        with patch("start.httpx.Client"), patch("start.os.getenv",return_value="fake"), \
                patch("start.Session",return_value=model):
            result, _ = self.invoke("--model","demo/m:free","--ask","3+4","--compare")
            self.assertEqual((result["answer"],result["raw"]),("7","raw"))
            model.ask_role.assert_called_once_with("3+4","baseline")
