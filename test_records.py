import unittest
from unittest.mock import Mock, patch

from engine import solve
from record_eval import evaluate


class RecordScope(unittest.TestCase):
    notes = ("[record A]\r\nCity: PRIVATE\r\nTicket: 123\r\n\r\n"
             "[record B]\r\nCity: ಬೆಂಗಳೂರು\r\n[archived] Ticket: 101\r\nTicket: 007")

    def test_all_families(self):
        results = evaluate()
        self.assertEqual(len(results), 6)
        for group, stats in results.items():
            self.assertEqual(stats, {"passed":50}, group)

    @patch("engine.research")
    def test_local_with_original_offsets(self, web):
        model = Mock()
        for q in ('fields[B]: city, ticket', 'verify JSON[B]: {"city":"ಬೆಂಗಳೂರು","ticket":"123"}'):
            r = solve(q, self.notes, model, share=True, compare=True, web=True,
                      facts={"city":"PRIVATE"}, turns=[dict(question="old",answer="PRIVATE")])
            self.assertEqual(r["fields"], {"city":"ಬೆಂಗಳೂರು","ticket":"007"})
            self.assertEqual(r["record_id"], "B")
            self.assertEqual([d["line"] for d in r["sources"]], [6,8])
            self.assertNotIn("PRIVATE", str(r))
            self.assertFalse(r["context_eligible"])
            if q.startswith("verify"):
                self.assertEqual(r["changed_fields"], ["ticket"])
        model.ask.assert_not_called()
        web.assert_not_called()

    @patch("engine.research")
    def test_bad_selector_never_leaves_device(self, web):
        model = Mock()
        for suffix in ["[]:", "[B", "[B]", "[B][A]:", "[a]:", "[A B]:", "[../B]:", "[Б]:"]:
            for keyword in ["fields", "verify JSON"]:
                r = solve(keyword+suffix+' {"city":"PRIVATE"}', self.notes, model,
                          compare=True, web=True, share=True)
                self.assertEqual(r["route"], "Clarify")
                self.assertNotIn("PRIVATE",str(r))
                self.assertEqual(r["sources"], [])
        web.assert_not_called()
        model.ask.assert_not_called()

    def test_invalid_boundaries(self):
        for notes in ["city: x\n[record A]\ncity: y", "[record A]\ncity: x\n[record B",
                      "[record A]\ncity: x\n[record A]", "[record A]\ncity: x\n[other]",
                      "[record A]\ncity: x\ncity: y", "[record A]\n[archived] city: old",
                      "[record A]\n[until 2000-01-01] city: old\n[record B]\ncity: y"]:
            r = solve("fields[A]: city", notes)
            self.assertEqual(r["route"], "Clarify", notes)
            self.assertNotIn("fields",r)

    def test_no_implicit_record_even_for_one_header(self):
        result = solve("fields: city", "[record A]\ncity: X")
        self.assertEqual(result["route"], "Clarify")
        self.assertIn("Select a record", result["answer"])
