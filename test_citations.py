import json
from unittest import TestCase
from unittest.mock import patch

from engine import solve
from test_policy import session


class Citation(TestCase):
    def test_non_ascii_offsets(self):
        text = "🚌 ಬೆಂಗಳೂರು buses do not run today."
        reply = json.dumps({"source":1,"quote":"run today"})
        r = solve("Do buses run?",text,session(reply,reply),share=True)
        self.assertEqual(r["calls"],1)
        span = r["citation"]
        self.assertEqual(text[span["start"]:span["end"]],span["quote"])
        self.assertTrue(text[:span["start"]].endswith("not "))
        self.assertIn("not run",r["answer"])
        self.assertEqual(r["route"], "Passage context")
        self.assertEqual(r["sources"][span["source"]-1]["text"],text)

    @patch("engine.research",return_value=[dict(kind="wiki",text="Launch at 5",label="Wiki",
                                                    url="https://en.wikipedia.org/?curid=1")])
    def test_repaired_citation(self, web):
        model = session('{"source":1,"quote":"5"}','{"source":2,"quote":"5"}')
        r = solve("launch","Launch at noon",model,share=True,web=True)
        self.assertEqual(r["citation"]["source"],2)
        self.assertEqual(r["citation"]["label"],"Wiki")
        self.assertEqual(r["calls"],2)

    def test_unsupported_no_span(self):
        for reply in ["{}",'{"source":2,"quote":"1"}','{"source":1,"quote":"missing"}']:
            r=solve("deadline","deadline Monday",session(reply,reply),share=True)
            self.assertNotIn("citation",r)
            self.assertEqual(r["route"],"Passage retrieval")

    def test_subword_or_ambiguous_selection(self):
        for text,quote in [("The trail is unsafe","safe"),("Early and late: late","late")]:
            reply = json.dumps({"source":1,"quote":quote})
            r = solve("trail late",text,session(reply,reply),share=True)
            self.assertEqual(r["route"],"Passage retrieval")
            self.assertNotIn("citation",r)
