import json
import unittest

from literal_json import project


class Projection(unittest.TestCase):
    def test_record(self):
        q = 'City is ಬೆಂಗಳೂರು. Ticket is "007". Count is -2. Return JSON with only keys count, city and ticket.'
        self.assertEqual(json.loads(project(q)), {"count":-2,"city":"ಬೆಂಗಳೂರು","ticket":"007"})

    def test_arrays(self):
        for values, kind, expected in [
                ("2 followed by -3", "integers", [2,-3]),
                ('"North Wing" followed by 007', "strings", ["North Wing","007"]),
                ('"a,b" followed by "true"', "strings", ["a,b","true"])]:
            q = f"In order, use {values}. Return a JSON array of 2 {kind}."
            self.assertEqual(json.loads(project(q)), expected)

    def test_abstain_on_extra_instructions_and_ambiguous_values(self):
        suffix = ". Return JSON with only keys name and age."
        for source in ["Name is Alex. Age is unknown", "Name is Alex. Age is 07",
                       "Name is Alex. Age is 10. Age is 12", "Age is 10",
                       "Name is Alex. Age is 10. Sex is female",
                       "Name is Alex. Age is 10 or 11", "Name is Alex. Age is true",
                       'Name is "\\ud800". Age is 10', "Name is Alex. Age is 2.5"]:
            self.assertIsNone(project(source + suffix), source)
        for q in ["City is Pune. Return JSON with only keys city and City.",
                  "City is Pune. Return JSON with only key city. Translate into French.",
                  "City is Pune. Return JSON with key city.",
                  "In order, use 5 followed by 3. Return a JSON array of 3 integers.",
                  "In order, use 5 followed by 3. Return a JSON array of 2 integers. Sort them.",
                  "In order, use 2 followed by 007. Return a JSON array of 2 integers."]:
            self.assertIsNone(project(q), q)
