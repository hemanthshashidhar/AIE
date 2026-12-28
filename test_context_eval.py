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

    def test_current_sets_and_history(self):
        from context_updates import evaluate as updates
        report = updates()
        self.assertEqual(sum(group["correct"] for group in report.values()), 32)
        self.assertEqual(sum(group["stale"] for group in report.values()), 0)

    def test_compound_field_takes_precedence(self):
        turns = exchanges("time and date: old", "time: noon", "date: today",
                          "time and date: new")
        self.assertEqual(select_context("Latest time and date?", turns)[1], [1,2,3])

    def test_missing_second_field_cannot_revive_an_old_value(self):
        turns = exchanges("city: old", "city: new")
        self.assertEqual(select_context("List my current city and language.", turns)[1], [1])

    def test_combined_budget_fails_closed(self):
        turns = exchanges("city: old", "city: "+"c"*1300, "person: "+"a"*1300)
        self.assertEqual(select_context("Latest city and person?", turns), ("", []))

    def test_selected_history_shared_by_both_arms(self):
        from engine import solve
        from test_policy import session
        turns = exchanges("city: OLD_A", "day: OLD_B", "day: NEW_B", "city: NEW_A")
        s = session("first", "second")
        result = solve("What are my current city and day?", turns=turns, session=s, compare=True)
        self.assertEqual(result["context_positions"], [2,3])
        for call in s.ask.call_args_list:
            self.assertNotIn("OLD_", call.args[0])
            self.assertIn("NEW_A", call.args[0])
            self.assertIn("NEW_B", call.args[0])
