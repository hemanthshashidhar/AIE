import re
import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from start import app_for


class Document(unittest.TestCase):
    def setUp(self):
        self.model = Mock()
        self.client = TestClient(app_for(self.model))
        self.addCleanup(self.client.close)
        self.client.headers["x-aie"] = re.search('"X-AIE":"([^"]+)"', self.client.get("/").text)[1]

    @patch("engine.research")
    @patch("start.Memory.edit")
    def test_local_only(self, memory, lookup):
        payload = dict(question="fields: score", document="score: 098", web=True,
                       share=True,recall=True,compare=True,mode="plan",review=True,
                       turns=[dict(question="private",answer="old")])
        result = self.client.post("/ask",json=payload).json()
        self.assertEqual(result["fields"],{"score":"098"})
        self.assertEqual(result["calls"],0)
        self.assertEqual(result["trace"][0],"Private document")
        self.assertNotIn("private",str(result).replace("Private document",""))
        lookup.assert_not_called()
        memory.assert_not_called()
        self.model.ask.assert_not_called()

    def test_no_mixing_or_binary(self):
        for extra in [dict(table="x\n3"),dict(notes="other"),dict(document="  "),dict(document="a\0b")]:
            payload = dict(question="color", document="color: blue")
            payload.update(extra)
            self.assertEqual(self.client.post("/ask",json=payload).status_code,400)
        self.model.ask.assert_not_called()

    def test_validation_never_echoes_file(self):
        for bad in ["PRIVATE"*6000,{"text":"PRIVATE"}]:
            result = self.client.post("/ask",json=dict(question="q",document=bad))
            self.assertEqual(result.status_code,422)
            self.assertNotIn("PRIVATE",result.text)

    def test_prompt_without_match_stays_local(self):
        result = self.client.post("/ask", json=dict(question="budget?",document="meeting Monday")).json()
        self.assertEqual(result["calls"],0)
        self.assertEqual(result["route"],"Clarify")
        self.model.ask.assert_not_called()
