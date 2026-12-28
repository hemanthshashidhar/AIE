"""E03. Running this module directly only verifies a previously completed local run."""
from datetime import datetime, timezone
import hashlib
from io import StringIO
import json
from pathlib import Path
from statistics import median

from benchmark import save
from hint_design import ARMS, DATA_ID, DESIGN_ID, cases, design, grade_choice
from ledger import parse_events
from paired import require_settings
from reconcile import match_entries


def _route(model, provider, run):
    return (model in (run["requested_model"], run["requested_model"].removesuffix(":free"))
            and isinstance(provider, str)
            and provider.casefold() == run["requested_provider"].casefold())


def run_hints(session):
    jobs = design()
    if (session.count or session.remaining < len(jobs) or session.output_tokens != 128
            or session.reviewer or not session.provider or not session.provider.strip()):
        raise ValueError("Use a fresh pinned E03 session with capacity for all jobs")
    path = session.path.with_suffix(".json")
    run = dict(mode="synthetic" if session.synthetic else "observed", split="hints-v1",
               requested_provider=session.provider, requested_model=session.model,
               cases_sha256=DATA_ID, design_sha256=DESIGN_ID, rows=[], halt="incomplete",
               temperature=0, max_tokens=128, started=datetime.now(timezone.utc).isoformat())
    save(path, run)
    for job in jobs:
        reply = session.ask(job["prompt"])
        if not _route(reply.model, reply.provider, run) or reply.cost != 0:
            raise ValueError("Unexpected route or charge")
        run["rows"].append(dict(id=job["id"], arm=job["arm"], model=reply.model,
            provider=reply.provider, calls=1, seconds=reply.seconds, tokens=reply.tokens,
            choice=grade_choice(reply.answer, reply.truncated)))
        save(path, run)
    journal = session.path.read_bytes()
    run["journal_sha256"] = hashlib.sha256(journal).hexdigest()
    run["halt"] = None
    report(run, journal)
    save(path, run)
    return path


def _scores(rows):
    keys = {key:label for key, _, _, label in cases()}
    correct, totals = {}, {}
    for arm in ARMS:
        subset = [row for row in rows if row["arm"] == arm]
        correct[arm] = {r["id"] for r in subset if r["choice"] == keys[r["id"]]}
        times = [r["seconds"] for r in subset]
        totals[arm] = dict(correct=len(correct[arm]), total=len(subset),
            invalid=sum(r["choice"] == "invalid" for r in subset),
            truncated=sum(r["choice"] == "truncated" for r in subset),
            tokens=sum(r["tokens"] for r in subset),
            median_seconds=median(times), max_seconds=max(times))
    changes = {}
    for target, base in (("guided","standard"), ("guided","raw"), ("standard","raw")):
        wins = sorted(correct[target] - correct[base])
        losses = sorted(correct[base] - correct[target])
        changes[target+"_vs_"+base] = dict(wins=wins, losses=losses,
                                           ties=len(keys)-len(wins)-len(losses))
    return totals, changes


def report(run, journal):
    require_settings(run)
    jobs = design()
    if (run.get("mode") not in ("synthetic", "observed") or run.get("split") != "hints-v1"
            or run.get("cases_sha256") != DATA_ID or run.get("design_sha256") != DESIGN_ID
            or not isinstance(run.get("requested_model"), str)
            or not run["requested_model"].endswith(":free")
            or not isinstance(run.get("requested_provider"), str) or not run["requested_provider"].strip()
            or not isinstance(run.get("rows"), list) or len(run["rows"]) != len(jobs)
            or len(journal) > 400000 or hashlib.sha256(journal).hexdigest() != run.get("journal_sha256")):
        raise ValueError("Incomplete or mismatched E03 run")
    rows = run["rows"]
    entries = list(parse_events(StringIO(journal.decode("utf8"))))
    if len(entries) != len(jobs):
        raise ValueError("E03 journal length mismatch")
    closures = journal.splitlines()[1::2]
    routes = set()
    for row, job, line in zip(rows, jobs, closures, strict=True):
        if (not isinstance(row, dict) or row.get("arm") != job["arm"] or row.get("id") != job["id"]
                or not _route(row.get("model"), row.get("provider"), run)
                or type(row.get("calls")) is not int or row["calls"] != 1
                or type(row.get("tokens")) is not int
                or type(row.get("seconds")) not in (float, int) or not 0 <= row["seconds"] <= 86400
                or row.get("choice") not in ("A", "B", "C", "truncated", "invalid")
                or json.loads(line).get("truncated") is not (row["choice"] == "truncated")):
            raise ValueError("Invalid E03 observation")
        routes.add((row["model"], row["provider"]))
    if len(routes) != 1:
        raise ValueError("E03 route changed")
    actual = match_entries(run, entries)
    totals, changes = _scores(rows)
    return dict(mode=run["mode"], model=rows[0]["model"], provider=rows[0]["provider"],
                actual=actual, arms=totals, paired=changes)


def _unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate E03 field")
    return data


def report_files(data, journal):
    """Parse original bytes so duplicate fields survive browser transport."""
    if not isinstance(data, bytes) or len(data) > 200000:
        raise ValueError("Invalid E03 manifest size")
    return report(json.loads(data, object_pairs_hook=_unique), journal)


def read_report(path):
    if path.suffix != ".json":
        raise ValueError("Choose an E03 manifest")
    with path.open("rb") as f:
        data = f.read(200001)
    with path.with_suffix(".jsonl").open("rb") as f:
        journal = f.read(400001)
    return report_files(data, journal)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    try:
        print(json.dumps(read_report(parser.parse_args().manifest), indent=2))
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, RecursionError):
        parser.error("Check the E03 manifest, attempt log, settings and protocol version.")
