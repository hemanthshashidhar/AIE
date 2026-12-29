"""Reproducible JSON copy and abstention checks. No model or stored prompts."""
from collections import Counter
import json
from random import Random

from engine import solve


def examples(seed=2912):
    rng = Random(seed)
    for i in range(40):
        tag = f"{i:04}"
        n = rng.randint(-900, 900)
        place = rng.choice(("ಕೋಲಾರ", "New Town", 'Hall "Q"', "北区", "Łódź", "X, Y"))
        quoted = json.dumps(place, ensure_ascii=False)
        source = f'Badge is "{tag}". Site is {quoted}. Seats is {n}. '
        out = "Output a JSON object with exactly these keys: seats, badge, site."
        yield "record", source+out, {"seats":n, "badge":tag, "site":place}
        yield "strings", (f"In order, use {quoted} followed by {tag} followed by {i}. "
                          "Provide a JSON array of exactly 3 strings."), [place, tag, str(i)]
        yield "integers", (f"In order, use {n} followed by {i} followed by {n}. "
                           "Output a JSON array of 3 integers."), [n,i,n]
        yield "conflict", source+f"Seats is {n+1}. "+out, None
        yield "ambiguous", source.replace(f'"{tag}"',tag)+out, None
        yield "transform", source+out+" Double the seat count.", None
        yield "missing", source.split(". ",1)[1]+out, None
        yield "order_change", (f"In order, use {n} followed by {i}. "
                               "Return a JSON array of 2 integers in descending order."), None


def evaluate():
    groups = {}
    for group, question, expected in examples():
        result = solve(question, max_calls=0)
        if result["calls"]:
            raise ValueError("Unexpected call")
        selected = result["route"] == "Literal JSON"
        if expected is None:
            outcome = "overreach" if selected else "abstained"
        elif not selected:
            outcome = "missed"
        else:
            # Compare canonical serialized objects, preserving types and array positions.
            actual = json.dumps(json.loads(result["answer"]), sort_keys=True)
            outcome = "exact" if actual == json.dumps(expected, sort_keys=True) else "wrong"
        groups.setdefault(group, Counter())[outcome] += 1
    return groups


if __name__ == "__main__":
    print(json.dumps(evaluate(), sort_keys=True))
