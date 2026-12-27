"""Check a completed benchmark against its adjacent, private attempt journal."""
import argparse
import json
from pathlib import Path

from ledger import attempts
from paired import summarize
from scorecard import validate


def reconcile(path):
    if path.suffix != ".json":
        raise ValueError("Expected a manifest.")
    run = json.loads(path.read_text(encoding="utf8"))
    cases, _ = validate(run, allow_smoke=True)
    if summarize(cases, run["rows"]) != run.get("summary"):
        raise ValueError("Summary differs from the recorded outcomes.")

    return check_journal(path, run)


def check_journal(path, run):
    """Cross-check validated jobs against the sequential attempt log."""
    entries = list(attempts(path.with_suffix(".jsonl")))
    return match_entries(run, entries)


def match_entries(run, entries):
    calls = total = 0
    for job in run["rows"]:
        tokens = 0
        for _ in range(job["calls"]):
            if calls >= len(entries):
                raise ValueError("Missing journal entries.")
            _, state, cost, count = entries[calls]
            if state != "ok" or cost != 0 or count is None:
                raise ValueError("Invalid usage or unexpected charge.")
            calls += 1
            tokens += count
        if tokens != job["tokens"]:
            raise ValueError("Job token mismatch.")
        total += tokens
    if calls != len(entries):
        raise ValueError("Unmatched journal entries.")
    return dict(mode=run["mode"], split=run["split"], jobs=len(run["rows"]),
                calls=calls, tokens=total, recorded_cost="0", matched=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    try:
        print(json.dumps(reconcile(parser.parse_args().manifest), indent=2))
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, RecursionError):
        parser.error("Cannot reconcile this run. Check both files and account usage before retrying.")
