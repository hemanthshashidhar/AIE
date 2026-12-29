"""Offline cross-record regression checks with synthetic notes."""
from collections import Counter
import json
from random import Random

from engine import solve


def cases():
    rng = Random(291221)
    for i in range(25):
        name = f"A-{i}"
        city = rng.choice(["ಬೆಂಗಳೂರು", "Hubballi", "Pune", "North Hall"])
        ticket = f"{rng.randrange(1000):04d}"
        target = {"city":city, "ticket":ticket}
        first = f"[record {name}]\ncity: {city}"
        other = f"[record B]\nticket: {ticket}"
        full = first + f"\nticket: {ticket}"
        rival = "[record B]\ncity: Other\nticket: 9999"
        ordered = [full, rival]
        rng.shuffle(ordered)
        for action, payload in (
                ("fields", "city, ticket"),
                ("verify JSON", '{"city":"Other","ticket":"9999"}')):
            plain = f"{action}: {payload}"
            scoped = f"{action}[{name}]: {payload}"
            yield "flat", plain, f"city: {city}\nticket: {ticket}", target
            yield "split", plain, first+"\n"+other, None
            yield "unselected", plain, full+"\n"+rival, None
            yield "selected", scoped, "\n".join(ordered), target
            yield "missing", scoped, first+"\n"+other, None
            yield "duplicate", scoped, full+"\n"+full, None


def evaluate():
    groups = {}
    for group, question, notes, expected in cases():
        r = solve(question, notes, max_calls=0)
        if r["calls"]:
            raise ValueError("Unexpected model call")
        if expected is None:
            ok = r["route"] == "Clarify" and not r["sources"] and "fields" not in r
        else:
            ok = r.get("fields") == expected and json.loads(r["answer"]) == expected
        groups.setdefault(group, Counter())["passed" if ok else "failed"] += 1
    return groups


if __name__ == "__main__":
    print(json.dumps(evaluate(), sort_keys=True))
