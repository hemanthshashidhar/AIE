"""Paired E01 pilot analysis. Does not invoke a model or read any credentials."""
from collections import defaultdict
from decimal import Decimal
from math import ceil, isfinite
from random import Random

from aie import parse_cost
from paired import summarize


def analyze(cases, rows):
    summary = summarize(cases, rows)
    groups = defaultdict(lambda: defaultdict(list))
    for case in cases:
        groups[case["category"]][case["family"]].append(case["id"])
    if (set(groups) != {"math", "context", "format"} or
            any(len(g) != 5 or any(len(ids) != 6 for ids in g.values())
                for g in groups.values())):
        raise ValueError("Expected five families of six in each E01 category")
    by_id = {(r["id"], r["arm"]): r for r in rows}
    for row in rows:
        seconds = row.get("seconds")
        if type(seconds) not in (int, float) or not isfinite(seconds) or seconds < 0:
            raise ValueError("Missing or invalid end-to-end latency")
    times = sorted(r["seconds"] for r in rows if r["arm"] == "selective")
    p95 = times[ceil(0.95*len(times))-1]

    def delta(ids):
        def score(arm):
            return sum(by_id[i, arm]["result"] == "correct" for i in ids)

        def cost(arm):
            return sum(parse_cost(by_id[i, arm]["cost"]) for i in ids)

        return (score("selective") - score("fixed"),
                cost("selective") - cost("fixed"),
                score("selective") - score("raw"))

    strata = [[delta(groups[cat][fam]) for fam in sorted(groups[cat])] for cat in sorted(groups)]
    rng = Random(7301)
    fixed_diff, cost_diff, raw_diff = [], [], []
    for _ in range(10000):
        draw = [rng.choice(group) for group in strata for _ in group]
        a, b, c = map(sum, zip(*draw))
        fixed_diff.append(a * 100 / len(cases))
        cost_diff.append(b)
        raw_diff.append(c * 100 / len(cases))

    def bounds(samples):
        samples.sort()
        return samples[249], samples[9749]

    fixed_ci = bounds(fixed_diff)
    raw_ci = bounds(raw_diff)
    cost_ci = bounds(cost_diff)
    fixed = Decimal(summary["overall"]["fixed"]["cost"])
    selective = Decimal(summary["overall"]["selective"]["cost"])
    gates = {"cost_interval": cost_ci[1] < 0,
             "savings": fixed > 0 and selective <= fixed * Decimal("0.9"),
             "quality": fixed_ci[0] >= -2,
             "latency": p95 <= 15}
    return {"paired": summary, "selective_p95_seconds": p95,
            "selective_minus_fixed_pp95": fixed_ci,
            "selective_minus_raw_pp95": raw_ci,
            "selective_minus_fixed_total_usd95": list(map(str, cost_ci)),
            "gates": gates, "replication_candidate": all(gates.values()),
            "raw_quality_signal": raw_ci[0] > 0}


def verified_report(manifest, cases):
    """Validate dataset identity, order and route before comparing observed rows."""
    from paired import ARMS, plan, require_settings
    from scorecard import metrics
    require_settings(manifest)
    design = plan(cases)
    if (manifest.get("mode") != "observed" or manifest.get("split") != "heldout"
            or type(manifest.get("planned")) is not int or manifest["planned"] != len(design["jobs"])
            or type(manifest.get("seed")) is not int
            or not all(isinstance(manifest.get(k),str) and manifest[k].strip() for k in ("model","provider"))):
        raise ValueError("A complete observed run is required")
    if manifest.get("seed") != design["seed"] or manifest.get("cases_sha256") != design["cases_sha256"]:
        raise ValueError("Evaluation design mismatch")
    rows = manifest.get("rows")
    if (not isinstance(rows, list) or not all(isinstance(r,dict) for r in rows)
            or [{"id": r.get("id"), "arm": r.get("arm")} for r in rows] != design["jobs"]):
        raise ValueError("Execution order mismatch")
    for r in rows:
        if type(r.get("tokens")) is not int or not 0 <= r["tokens"] <= 10_000_000:
            raise ValueError("Invalid recorded tokens")
        if any(r.get(key) != manifest[key] for key in ("model", "provider")):
            raise ValueError("Route mismatch")
        maximum = 1 if r["arm"] in ("raw", "prompt") else 2
        if type(r["calls"]) is not int or not 1 <= r["calls"] <= maximum:
            raise ValueError("Call count mismatch")
        if r["arm"] == "fixed" and r["result"] != "failed" and r["calls"] != 2:
            raise ValueError("Fixed repair missing")
    if manifest.get("summary") != summarize(cases,rows):
        raise ValueError("Saved totals do not match the observations")
    report = analyze(cases, rows)
    report["usage"] = {arm:metrics([r for r in rows if r["arm"] == arm]) for arm in ARMS}
    return report


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path
    import hashlib

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    data = Path(__file__).with_name("heldout_v1.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != "ff04f97d28207da207822524de0ff0368534e24761cd1540abdd388f40173fc1":
        parser.error("Frozen benchmark changed")
    try:
        report = verified_report(json.loads(args.manifest.read_text(encoding="utf8")), json.loads(data))
    except (OSError, KeyError, TypeError, ValueError, ArithmeticError, RecursionError):
        parser.error("Expected a complete observed E01 held-out manifest with consistent usage.")
    print(json.dumps(report, indent=2))
