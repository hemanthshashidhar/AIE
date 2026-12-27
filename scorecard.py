"""Rebuild development comparisons from paired records without model access."""
from collections import Counter
from math import ceil, isfinite
from statistics import median

from aie import load_cases, parse_cost
from paired import ARMS, plan, require_settings, summarize


def development_cases(split):
    cases = load_cases()
    if split == "pilot":
        return [cases[i] for i in (0, 6, 11, 17, 22, 25)]
    if split == "development":
        return cases
    raise ValueError("Only pilot and development runs are eligible.")


def validate(manifest, *, allow_smoke=False):
    require_settings(manifest)
    if manifest.get("mode") not in ("observed", "synthetic"):
        raise ValueError("Expected a benchmark manifest.")
    if allow_smoke and manifest.get("split") == "smoke":
        cases = load_cases()[:1]
    else:
        cases = development_cases(manifest.get("split"))
    design = plan(cases)
    if (type(manifest.get("seed")) is not int or manifest.get("seed") != design["seed"]
            or type(manifest.get("planned")) is not int
            or manifest.get("cases_sha256") != design["cases_sha256"]
            or manifest.get("planned") != len(design["jobs"])):
        raise ValueError("Incomplete run or changed dataset.")
    rows = manifest["rows"]
    if not isinstance(rows,list) or len(rows)!=len(design["jobs"]):
        raise ValueError("Incorrect observation count.")
    for row,job in zip(rows, design["jobs"], strict=True):
        if not isinstance(row,dict) or any(row[key]!=job[key] for key in ("arm","id")):
            raise ValueError("Unexpected case or strategy order.")
        for key in ("model","provider"):
            if not isinstance(row[key],str) or not row[key].strip() or row[key]!=manifest[key]:
                raise ValueError("Inconsistent model or provider.")
        expected = {"raw":(1,), "prompt":(1,), "fixed":(2,), "selective":(1,2)}
        if type(row["calls"]) is not int or row["calls"] not in expected[row["arm"]]:
            raise ValueError("Invalid call count.")
        if type(row["tokens"]) is not int or not 0 <= row["tokens"] <= 10000000:
            raise ValueError("Invalid token usage.")
        if type(row["seconds"]) not in (int,float) or not 0 <= row["seconds"] <= 86400 or not isfinite(row["seconds"]):
            raise ValueError("Invalid latency.")
        if parse_cost(row["cost"]) != 0:
            raise ValueError("Only free-model runs are supported.")
    expected_summary = summarize(cases,rows)
    if "summary" in manifest and manifest["summary"] != expected_summary:
        raise ValueError("Summary disagrees with observations")
    return cases, {(row["id"],row["arm"]): row for row in rows}


def metrics(rows):
    times = sorted(r["seconds"] for r in rows)
    return dict(correct=sum(r["result"]=="correct" for r in rows), total=len(rows),
                failed=sum(r["result"]=="failed" for r in rows),
                tokens=sum(r["tokens"] for r in rows), calls=sum(r["calls"] for r in rows),
                median_seconds=round(median(times),3), p95_seconds=round(times[ceil(.95*len(times))-1],3))


def scorecard(manifest):
    cases, data = validate(manifest)
    ids = [c["id"] for c in cases]

    def pick(train):
        def objective(arm):
            m = metrics([data[i,arm] for i in train])
            return (-m["correct"], m["calls"], m["tokens"], ARMS.index(arm))
        return min(ARMS,key=objective)

    def evaluate(choices):
        selected = [data[i,choices[i]] for i in ids]
        result = metrics(selected)
        result["wins"] = [r["id"] for r in selected if r["result"]=="correct" and
                          data[r["id"],"raw"]["result"]!="correct"]
        result["losses"] = [r["id"] for r in selected if r["result"]!="correct" and
                            data[r["id"],"raw"]["result"]=="correct"]
        return result

    report = dict(mode=manifest["mode"], split=manifest["split"], model=manifest["model"],
                  provider=manifest["provider"], strategies={arm:evaluate(dict.fromkeys(ids,arm))
                                                            for arm in ARMS})
    if manifest["split"]=="development":
        # Each prediction excludes all four observations for that test item.
        grouped = {kind:[c["id"] for c in cases if c["category"]==kind]
                   for kind in sorted({c["category"] for c in cases})}
        choices = {i:pick([other for other in group if other!=i])
                   for group in grouped.values() for i in group}
        control = {i:pick([other for other in ids if other!=i]) for i in ids}
        report["leave_one_out"] = dict(by_category=evaluate(choices),global_choice=evaluate(control),
                                       selection_counts=dict(Counter(choices.values())))
        report["candidate_by_category"] = {k:pick(group) for k,group in grouped.items()}
    return report
