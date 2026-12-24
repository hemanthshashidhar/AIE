import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace
import httpx
from fastapi.testclient import TestClient
from knowledge import Memory, local, select_quote, wiki
from engine import solve
from start import app_for


class KnowledgeTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)/"local.sqlite"
        self.mem=Memory(self.path)

    def test_profile_lifecycle(self):
        self.assertEqual(self.mem.edit("a"),{})
        self.assertFalse(self.path.exists())
        self.mem.edit("a","System","Fedora")
        self.assertEqual(Memory(self.path).edit("a"),{"system":"Fedora"})
        self.mem.edit("a","SYSTEM","Mint")
        self.assertEqual(self.mem.edit("b"),{})
        self.assertEqual(self.mem.edit("a"),{"system":"Mint"})
        self.assertEqual(self.mem.edit("a","system"),{})

    def test_invalid_profile(self):
        with self.assertRaises(ValueError):
            self.mem.edit("../other","x","abc")

    def test_memory_http(self):
        with TestClient(app_for(memory_path=self.path)) as client:
            token=re.search('"X-AIE":"([^"]+)"',client.get("/").text)[1]
            self.assertEqual(client.post("/memory",json={}).status_code,403)
            client.headers.update({"x-aie":token})
            client.post("/memory",json={"name":"editor","value":"VS Code"})
            q=dict(question="my editor?")
            self.assertNotIn("VS Code",client.post("/ask",json=q).text)
            self.assertIn("VS Code",client.post("/ask",json=dict(q,recall=True)).text)
            self.assertEqual(client.post("/memory",json={"name":"editor"}).json(),{})

    def test_memory_stays_local(self):
        s=Mock()
        r=solve("laptop?", "laptop manual",s,share=True,facts={"laptop":"PRIVATE"})
        self.assertIn("PRIVATE",r["answer"])
        s.ask.assert_not_called()

    def test_long_line(self):
        docs=local("target","unrelated "*250+"target",{})
        self.assertEqual(docs[0]["line"],1)
        self.assertIn("target",docs[0]["text"])

    def test_checked_quote(self):
        docs=[dict(text="Time 10am",label="One")]
        generate=Mock(side_effect=['{"source":2,"quote":"10am"}','{"source":1,"quote":"10am"}'])
        self.assertEqual(select_quote("time",docs,generate),"One · 10am")
        self.assertEqual(generate.call_count,2)

    def test_invented_claim_rejected(self):
        s=Mock()
        s.ask.return_value=SimpleNamespace(answer='{"source":1,"quote":"tomorrow"}',tokens=1,model="mock",provider="mock")
        r=solve("meeting?", "meeting Friday", s, share=True)
        self.assertNotIn("tomorrow", r["answer"])
        self.assertEqual(r["calls"],2)

    def test_wiki(self):
        def serve(req):
            self.assertEqual(req.url.host,"en.wikipedia.org")
            self.assertEqual(req.url.params["gsrsearch"],"Python")
            return httpx.Response(200,json={"query":{"pages":[dict(title="Test",pageid=5,extract="text")]}})
        with httpx.Client(transport=httpx.MockTransport(serve)) as client:
            self.assertEqual(wiki("Python",client)[0]["url"],"https://en.wikipedia.org/?curid=5")

    @patch("engine.research",side_effect=httpx.ConnectError("offline"))
    def test_unavailable_abstains(self, lookup):
        s=Mock()
        r=solve("news?",session=s,web=True)
        self.assertIn("unavailable",r["check"])
        s.ask.assert_not_called()
        solve("1+1",web=True)
        solve("news?")
        lookup.assert_called_once()
