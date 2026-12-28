"""Offline arithmetic regression set. The expected values use integer identities."""
from collections import Counter
from fractions import Fraction
from random import Random
import json

from engine import solve


def examples(seed=28):
    rng = Random(seed)
    for _ in range(25):
        a, b = rng.randint(1, 999), rng.randint(1, 999)
        d = rng.choice([3, 7, 11, 13, 17, 19])
        n = a*d + 1
        yield "decimal", f"({a} + {b}) / 8", Fraction(a+b, 8)
        yield "fraction", f"{n}/{d}", Fraction(n, d)
        yield "cancellation", f"({n}/{d})*{d} - 1", a*d
        yield "percent", f".5% of {b}", Fraction(b, 200)
        # The legacy textual rewrite misreads a fraction as division by a rate.
        yield "ambiguous", f"{a}/{d}% of {b}", None
        yield "ambiguous_plan", f"calc: price = {a}/{d}% of {b}", None


def evaluate():
    totals = {}
    for group, question, key in examples():
        tally = totals.setdefault(group, Counter())
        result = solve(question, max_calls=0)
        assert result["calls"] == 0
        if result["route"] in ("Clarify", "Check plan"):
            outcome = "correct" if key is None else "missed"
        else:
            value = result["steps"][-1]["value"] if result.get("steps") else result["answer"]
            outcome = "correct" if Fraction(value) == key else "wrong"
        tally[outcome] += 1
    return totals


if __name__ == "__main__":
    print(json.dumps(evaluate(), sort_keys=True))
