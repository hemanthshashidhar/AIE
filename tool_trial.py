"""E02 v1. Offline coverage by default. One raw request per pair in live runs."""
from datetime import datetime, timezone
import hashlib
from io import StringIO
import json
from math import isfinite
from pathlib import Path
from statistics import median
from time import perf_counter

from aie import grade, parse_cost
from benchmark import save
from engine import solve
from ledger import parse_events
from reconcile import match_entries

DIGEST = "8fa1e7e01053b87290583457e62da4fcaf7e7374927b078ad8a202c265a9c7ff"
ROUTES = {"Calculator", "Time interval", "List arithmetic", "Discount"}
CONTRACT = "\nReply with just the decimal number. No units, grouping separators or explanation."


def cases():
    data = Path(__file__).with_name("tool_cases_v1.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("E02 case file changed")
    return json.loads(data)


def local_choice(question):
    start = perf_counter()
    result = solve(question, max_calls=0)
    elapsed = perf_counter() - start
    if result["route"] in ROUTES:
        return result["route"], result["answer"], elapsed
    return None, None, elapsed


def preflight():
    selected, errors, fallback = [], [], []
    for key, _, prompt, expected in cases():
        route, answer, _ = local_choice(prompt)
        if route is None:
            fallback.append(key)
        else:
            selected.append(key)
            if not grade("math", expected, answer):
                errors.append(key)
    return dict(mode="local-only", selected=selected, local_errors=errors, fallback=fallback,
                model_calls=0)


def run_trial(session):
    if session.output_tokens != 128:
        raise ValueError("Benchmark output limit must be 128 tokens")
    questions = cases()
    if (not session.provider or not session.provider.strip() or session.reviewer
            or session.count or session.remaining < len(questions)):
        raise ValueError("Use a fresh pinned session with capacity for all E02 cases")
    path = session.path.with_suffix(".json")
    run = dict(split="tools-v1", mode="synthetic" if session.synthetic else "observed",
               cases_sha256=DIGEST, started=datetime.now(timezone.utc).isoformat(),
               requested_model=session.model, requested_provider=session.provider,
               temperature=0, max_tokens=128, rows=[], halt="incomplete")
    save(path, run)
    for key, family, prompt, expected in questions:
        route, answer, elapsed = local_choice(prompt)
        raw = session.ask(prompt + CONTRACT)
        run["rows"].append(dict(id=key, family=family, route=route, local_seconds=elapsed,
            raw_ok=grade("math", expected, raw.answer),
            local_ok=grade("math", expected, answer) if route else None,
            model=raw.model, provider=raw.provider, calls=1, tokens=raw.tokens,
            cost=str(raw.cost), seconds=raw.seconds))
        save(path, run)
    run["journal_sha256"] = hashlib.sha256(session.path.read_bytes()).hexdigest()
    run["halt"] = None
    summarize_trial(path, run)
    save(path, run)
    return path


def _scores(rows):
    wins, losses, errors = [], [], []
    fallback = [r for r in rows if r["route"] is None]
    for row in rows:
        if row["route"] is None:
            continue
        if not row["local_ok"]:
            errors.append(row["id"])
        if row["local_ok"] != row["raw_ok"]:
            (wins if row["local_ok"] else losses).append(row["id"])
    baseline = sum(r["raw_ok"] for r in rows)
    return dict(total=len(rows), raw_correct=baseline, tool_first_correct=baseline+len(wins)-len(losses),
                wins=wins, losses=losses, ties=len(rows)-len(wins)-len(losses),
                local_attempts=len(rows)-len(fallback), local_errors=errors,
                projected_calls=len(fallback), projected_tokens=sum(r["tokens"] for r in fallback))


def summarize_trial(path, run=None):
    if run is None:
        run = json.loads(path.read_text(encoding="utf8"))
    with path.with_suffix(".jsonl").open("rb") as f:
        journal = f.read(200001)
    return paired_report(run, journal)


def paired_report(run, journal):
    if len(journal) > 200000 or not isinstance(run, dict) or run.get("journal_sha256") != hashlib.sha256(journal).hexdigest():
        raise ValueError("Journal does not match this run")
    questions = cases()
    if (not isinstance(run, dict) or run.get("split") != "tools-v1"
            or run.get("mode") not in ("synthetic", "observed") or run["halt"] is not None
            or run["cases_sha256"] != DIGEST or run["temperature"] != 0 or run["max_tokens"] != 128
            or not isinstance(run["rows"], list) or len(run["rows"]) != len(questions)
            or not isinstance(run["requested_provider"], str) or not run["requested_provider"].strip()
            or not isinstance(run["requested_model"], str) or not run["requested_model"].endswith(":free")):
        raise ValueError("Invalid or incomplete E02 run")
    rows = run["rows"]
    endpoints = set()
    for row, (key, family, prompt, expected) in zip(rows, questions, strict=True):
        route, answer, _ = local_choice(prompt)
        local_ok = grade("math", expected, answer) if route else None
        if (not isinstance(row, dict) or row["id"] != key or row["family"] != family
                or row["route"] != route or row["local_ok"] is not local_ok
                or type(row["raw_ok"]) is not bool or type(row["calls"]) is not int or row["calls"] != 1
                or type(row["tokens"]) is not int or not 0 <= row["tokens"] <= 10000000
                or parse_cost(row["cost"]) != 0 or not isinstance(row["provider"], str)
                or not row["provider"].strip() or row["model"] not in
                (run["requested_model"], run["requested_model"].removesuffix(":free"))
                or any(type(t) not in (float, int) or not 0 <= t <= 86400 or not isfinite(t)
                       for t in (row["seconds"], row["local_seconds"]))):
            raise ValueError("Inconsistent job or local policy changed")
        endpoints.add((row["model"], row["provider"]))
    if len(endpoints) != 1:
        raise ValueError("Route changed")
    entries = list(parse_events(StringIO(journal.decode("utf8"))))
    actual = match_entries(run, entries)
    return dict(mode=run["mode"], model=rows[0]["model"], provider=rows[0]["provider"],
                actual=actual, overall=_scores(rows),
                families={f:_scores([r for r in rows if r["family"] == f])
                          for f in sorted({r["family"] for r in rows})},
                median_local_seconds=median(r["local_seconds"] for r in rows),
                median_provider_seconds=median(r["seconds"] for r in rows))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        print(json.dumps(summarize_trial(args.manifest) if args.manifest else preflight(), indent=2))
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, RecursionError):
        parser.error("Check the E02 dataset, matching implementation, manifest and attempt log.")
