import unittest

from engine import solve
from policy import infer
from test_policy import session

FENCE = chr(96)*3


class Structured(unittest.TestCase):
    def test_exact_keys(self):
        for q in ["Return JSON with only keys city, country.",
                  "Output a JSON object with exactly these keys: city and country."]:
            spec = infer(q)
            self.assertFalse(spec.errors('{"city":"Bengaluru","country":"India"}'))
            self.assertTrue(spec.errors('{"city":1,"country":2,"extra":3}'))
            self.assertTrue(spec.errors('{"city":1}'))
        self.assertFalse(infer("Return JSON with keys city, country.").errors(
            '{"country":2,"city":1,"extra":3}'))

    def test_array_types_and_sizes(self):
        for kind,good,bad in [
            ("integers","[1,2]","[1,true]"), ("numbers","[1,2.0]","[false,1.0]"),
            ("strings",'["a","b"]','["a",2]'), ("booleans","[true,false]","[1,0]"),
            ("objects","[{},{}]","[{},[]]"), ("arrays","[[],[]]","[[],null]")]:
            with self.subTest(kind=kind):
                spec = infer("Return a JSON array of exactly 2 "+kind+".")
                self.assertFalse(spec.errors(good))
                for value in ["[]",bad,"{}"]:
                    self.assertTrue(spec.errors(value))

    def test_local_unwrap(self):
        answer = '{"n": 1.200e-07, "name":"ಅಕ್ಷರ"}'
        for tag in ("JSON","json",""):
            model = session(FENCE+tag+"\r\n"+answer+"\r\n"+FENCE,"unused")
            result = solve("Return JSON with keys n and name.",session=model)
            self.assertEqual(result["calls"],1)
            self.assertEqual(result["answer"],answer)
            self.assertTrue(result["format_valid"])
            self.assertIn("Removed a JSON code fence locally",result["trace"])

    def test_no_lossy_cleanup(self):
        for bad in ["prefix "+FENCE+"\n{}\n"+FENCE,
                    FENCE+'json\n{"a":0,"a":2}\n'+FENCE,
                    FENCE+'python\n{}\n'+FENCE,
                    FENCE+'\n{}\n'+FENCE+'\nExplanation']:
            result = solve("Return JSON",session=session(bad),max_calls=1)
            self.assertFalse(result["format_valid"])
            self.assertEqual(result["answer"],bad)

    def test_repair_rechecked(self):
        result = solve("Return JSON array of 2 integers.",
                       session=session("[1,true]", FENCE+"\n[1,2]\n"+FENCE))
        self.assertTrue(result["format_valid"])
        self.assertEqual(result["calls"],2)
        self.assertEqual(result["answer"],"[1,2]")
