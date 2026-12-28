"""Regression cases for multiple changing declarations in an eight-turn window."""
from collections import Counter
import json

from context_eval import TOPICS, FILL
from conversation import MAX_CONTEXT, select_context


def cases():
    for i, (first, a, b) in enumerate(TOPICS):
        second, c, d = TOPICS[(i+1) % len(TOPICS)]
        third, e, f = TOPICS[(i+2) % len(TOPICS)]
        turns = [dict(question=f"{key}: {value}", answer="Noted.") for key, value in
                 [(first,a),(first,b),(second,c),(second,d),(third,e),(third,f)]]
        filler = [dict(question=q, answer=r) for q,r in FILL[:2]]
        yield "two_recent", f"List my current {first} and {second}.", (
            filler+turns[:4]), {3,5}, {2,4}
        yield "uneven", f"What are my latest {first} and {second}?", (
            turns[:2]+filler+turns[2:4]), {1,5}, {0,4}
        yield "three", f"Show the updated {first}, {second}, and {third}.", (
            turns+filler), {1,3,5}, {0,2,4}
        yield "historical", f"How did my {first} and {second} change?", (
            filler+turns[:4]), {2,3,4,5}, set()


def evaluate():
    results = {}
    for group, question, turns, need, avoid in cases():
        _, selected = select_context(question, turns)
        if (len(selected) > 4 or selected != sorted(set(selected)) or
                len(json.dumps([turns[i] for i in selected], ensure_ascii=False)) > MAX_CONTEXT):
            raise ValueError("Invalid selection")
        tally = results.setdefault(group, Counter())
        missing, stale = bool(need.difference(selected)), bool(avoid.intersection(selected))
        tally.update(total=1, missing=missing, stale=stale, correct=not missing and not stale)
    return results


if __name__ == "__main__":
    print(json.dumps(evaluate(), sort_keys=True))
