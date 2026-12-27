import json
from unittest import TestCase

from context_eval import evaluate
from conversation import select_context


def exchanges(*questions):
    return [dict(question=q,answer="OK") for q in questions]


class ContextSelection(TestCase):
    def test_scenarios(self):
        report = evaluate()
        self.assertEqual(sum(v["both_conditions_met"] for v in report.values()),40)
        self.assertEqual(report["changed"]["stale"],0)
        self.assertEqual(report["history"]["covered"],8)

    def test_keep_history_intact(self):
        turns = exchanges("City: Paris", "City=Rome")
        original = json.dumps(turns)
        prompt, selected = select_context("What is my CURRENT city?",turns)
        self.assertEqual(selected,[1])
        self.assertNotIn("Paris",prompt)
        self.assertEqual(select_context("Which city did I list before?",turns)[1],[0,1])
        self.assertEqual(json.dumps(turns),original)

    def test_ignore_assistant_declarations(self):
        turns = exchanges("team: north","What comes next?")
        turns[1]["answer"] = "team: south"
        self.assertEqual(select_context("latest team?",turns)[1],[0,1])

    def test_latest_wins_over_repeated_old_terms(self):
        turns = exchanges("home city: City Home City", "home city: Mysuru",
                          "Travel", "Sample", "Heading", "Budget", "Other", "Done")
        prompt,selected = select_context("show the updated home city",turns)
        self.assertNotIn(0,selected)
        self.assertIn(1,selected)
        self.assertNotIn("City Home City",prompt)

    def test_dont_substitute_stale_when_large(self):
        turns = exchanges("city: A","city: "+"B"*2500,"other")
        self.assertEqual(select_context("current city?",turns),("",[]))

    def test_different_fields_remain(self):
        turns = exchanges("room: A","classroom: B")
        self.assertEqual(select_context("current room?",turns)[1],[0,1])
