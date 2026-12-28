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

    def test_numeric_fragments_preserve_the_passage_without_retry(self):
        for value, quote in [
                ("-5", "5"), ("− 20", "20"), ("15%", "15"), ("15 %", "15"),
                ("₹9", "9"), ("$1,200.50", "200"), ("12.50", "12"), (".75", "75"),
                ("12:30", "30"), ("2026-10-03", "2026"), ("A-123", "123"),
                ("2/3", "3"), ("2 kg", "2"), ("5–10", "5"), ("≤ 17", "17"),
                ("at most 26", "26"), ("tentative opening", "opening")]:
            with self.subTest(value=value):
                text = "Reported amount is " + value + "."
                reply = json.dumps({"source":1, "quote":quote})
                result = solve("Reported amount?", text, session(reply, reply), share=True)
                self.assertEqual(result["calls"], 1)
                self.assertEqual(result["route"], "Passage context")
                self.assertIn(text, result["answer"])

    def test_complete_spans_remain_usable(self):
        for value in ("12.5%", "2026-10-03", "12:30", "19", "₹50", "ಬೆಂಗಳೂರು", "A-123"):
            text = "Reported amount is " + value + "."
            reply = json.dumps({"source":1,"quote":value})
            result = solve("Reported amount?", text, session(reply,reply), share=True)
            self.assertEqual(result["route"], "Source quotation", value)

    def test_combining_character_and_identifier_boundaries(self):
        for value, quote in [("ಬೆಂಗಳೂರು", "ಬೆ"), ("cafe\u0301", "cafe"),
                             ("API_TOKEN", "TOKEN"), ("be\u200dta", "ta")]:
            text = "Reported label is " + value
            reply = json.dumps({"source":1,"quote":quote})
            result = solve("Reported label?", text, session(reply,reply), share=True)
            self.assertEqual(result["route"], "Passage retrieval", value)

    def test_normalized_edges_keep_offsets_and_ambiguity_checks(self):
        for text, expected in [("Item  7 in stock", True), ("Item  7 in stock, 7.", False)]:
            reply = '{"source":1,"quote":"  7 "}'
            result = solve("Item?", text, session(reply,reply), share=True)
            self.assertEqual("citation" in result, expected)
            if expected:
                span = result["citation"]
                self.assertEqual(text[span["start"]:span["end"]], "7")
