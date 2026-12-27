"""Offline E01 design and analysis. Keep grading keys out of model requests."""
from collections import Counter
from decimal import Decimal
import hashlib
import json
from random import Random

from aie import load_cases, parse_cost

ARMS = ("raw", "prompt", "fixed", "selective")


def require_settings(manifest):
    """All current experiments use deterministic sampling and one fixed output ceiling."""
    if (not isinstance(manifest, dict) or type(manifest.get("temperature")) not in (int,float)
            or manifest["temperature"] != 0 or type(manifest.get("max_tokens")) is not int
            or manifest["max_tokens"] != 128 or manifest.get("halt", "incomplete") is not None):
        raise ValueError("Incomplete run or mismatched generation settings")


def plan(cases, seed=24):
    rng = Random(seed)
    jobs = []
    seen = set()
    for case in cases:
        case_id = case["id"]
        if not case_id or case_id in seen:
            raise ValueError("Missing or duplicate ID")
        seen.add(case_id)
        order = list(ARMS)
        rng.shuffle(order)
        jobs.extend({"id": case_id, "arm": arm} for arm in order)
    digest = hashlib.sha256(json.dumps(cases, sort_keys=True).encode()).hexdigest()
    return {"seed": seed, "cases_sha256": digest, "jobs": jobs}


def summarize(cases, rows):
    """Require complete paired observations, including explicitly failed attempts."""
    expected = {(j["id"], j["arm"]) for j in plan(cases)["jobs"]}
    table = {}
    routes = set()
    for row in rows:
        key = row["id"], row["arm"]
        if key in table or key not in expected:
            raise ValueError("Duplicate or unexpected observation")
        if row["result"] not in ("correct", "wrong", "failed"):
            raise ValueError("Invalid outcome")
        if not row["provider"] or not row["model"]:
            raise ValueError("Missing route")
        routes.add((row["model"], row["provider"]))
        table[key] = (row["result"], parse_cost(row["cost"]))
    if not expected or table.keys() != expected or len(routes) != 1:
        raise ValueError("Require complete observations on one model and provider")

    def report(ids):
        out = {}
        for arm in ARMS:
            observations = [table[i, arm] for i in ids]
            counts = Counter(result for result, _ in observations)
            spent = sum((cost for _, cost in observations), Decimal(0))
            differences = [int(table[i, arm][0] == "correct") -
                           int(table[i, "raw"][0] == "correct") for i in ids]
            out[arm] = dict(counts=dict(counts), total=len(ids), cost=str(spent),
                            cost_per_correct=str(spent / counts["correct"]) if counts["correct"] else None,
                            wins=differences.count(1), losses=differences.count(-1),
                            ties=differences.count(0))
        return out

    categories = sorted({c["category"] for c in cases})
    return {"overall": report([c["id"] for c in cases]),
            "categories": {cat: report([c["id"] for c in cases if c["category"] == cat])
                           for cat in categories}}


if __name__ == "__main__":
    print(json.dumps(plan(load_cases()), indent=2))
