"""Check a completed benchmark against its adjacent, private attempt journal."""
import argparse
import json
from pathlib import Path

from aie import parse_cost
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
    def event(log, attempt, state):
        line = log.readline()
        if not line.endswith("\n"):
            raise ValueError("Missing or truncated journal event.")
        record = json.loads(line)
        if (not isinstance(record, dict) or type(record.get("attempt")) is not int
                or record["attempt"] != attempt or record.get("state") != state):
            raise ValueError("Unexpected journal sequence.")
        return record

    calls = total = 0
    with path.with_suffix(".jsonl").open(encoding="utf8") as log:
        for job in run["rows"]:
            tokens = 0
            for _ in range(job["calls"]):
                calls += 1
                event(log, calls, "started")
                result = event(log, calls, "ok")
                if (parse_cost(result.get("cost")) != 0
                        or type(result.get("tokens")) is not int or result["tokens"] < 0):
                    raise ValueError("Invalid usage or unexpected charge.")
                tokens += result["tokens"]
            if tokens != job["tokens"]:
                raise ValueError("Job token mismatch.")
            total += tokens
        if log.read(1):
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
