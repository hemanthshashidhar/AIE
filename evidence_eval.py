"""Offline exact source-set diagnostic. These fixtures do not assess answer quality."""
from collections import Counter
import hashlib
import json
from pathlib import Path

from knowledge import local


def evaluate():
    data = Path(__file__).with_name("evidence_cases.json").read_bytes()
    cases = json.loads(data)
    matched, totals = Counter(), Counter()
    misses = []
    for i, (kind, question, notes, expected) in enumerate(cases, 1):
        actual = {d["line"] for d in local(question, notes, {})}
        totals[kind] += 1
        if actual == set(expected):
            matched[kind] += 1
        else:
            misses.append(i)
    return dict(sha256=hashlib.sha256(data).hexdigest(), total=len(cases),
                matched=sum(matched.values()), misses=misses,
                groups={k: [matched[k], totals[k]] for k in totals})


if __name__ == "__main__":
    print(json.dumps(evaluate()))
