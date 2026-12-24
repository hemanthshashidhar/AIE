"""Offline end-to-end wiring check. All responses and fees are invented."""
from collections import deque
from decimal import Decimal
import json

import httpx

from aie import CallLimit, grade, load_cases, parse_cost
from paired import plan, summarize
from replay import attempt, event, FIXTURE_RESERVE
from workflow import run


class Stopped(RuntimeError):
    def __init__(self, reason, ledger, spent):
        super().__init__(reason)
        self.partial = {"mode": "synthetic_only", "halt": reason, "ledger": ledger,
                        "known_spend": str(spent), "summary": None}


class InvalidAnswer(Exception):
    pass


def simulate(cap="0.20", max_calls=180, *, faults=None):
    cases = load_cases()
    tasks = plan(cases)
    index = {case["id"]: case for case in cases}
    rows = []
    limit = CallLimit(max_calls)
    ceiling = parse_cost(cap)
    spent = Decimal(0)
    ledger = []
    queue = deque()

    def mock(request):
        fixture = (faults or {}).get(len(ledger), event(queue.popleft()))
        if fixture == "timeout":
            raise httpx.ReadTimeout("synthetic", request=request)
        return httpx.Response(200, json=fixture)

    def generate(prompt):
        nonlocal spent
        if len(ledger) >= max_calls:
            raise Stopped("call_limit", ledger, spent)
        if spent + FIXTURE_RESERVE > ceiling:
            raise Stopped("cost_limit", ledger, spent)
        record, answer, halt = attempt(client, limit, prompt)
        ledger.append(dict(job, **record))
        if record["cost"] is not None:
            spent += Decimal(record["cost"])
        if halt:
            raise Stopped(halt, ledger, spent)
        if answer is None:
            raise InvalidAnswer
        return answer

    with httpx.Client(transport=httpx.MockTransport(mock), trust_env=False) as client:
        for job in tasks["jobs"]:
            case = index[job["id"]]
            # Deliberately crude constant outputs. No grader key reaches the mock.
            queue.clear()
            queue.extend(["0", "1"])
            before = spent
            start = len(ledger)
            try:
                answer, _ = run(case["prompt"], job["arm"], generate)
            except InvalidAnswer:
                outcome = "failed"
            else:
                ok = grade(case["category"], case["expected"], answer)
                outcome = "correct" if ok else "wrong"
            rows.append(dict(job, model="fixture", provider="mock", calls=len(ledger)-start,
                             cost=str(spent - before), result=outcome))
    return {"mode": "synthetic_only", "network_calls": 0, "jobs": len(rows),
            "attempts": len(ledger), "ledger": ledger, "fixture_spend": str(spent), "seed": tasks["seed"],
            "cases_sha256": tasks["cases_sha256"], "summary": summarize(cases, rows)}


if __name__ == "__main__":
    try:
        report = simulate()
    except Stopped as exc:
        print(json.dumps(exc.partial, indent=2))
        raise SystemExit(1)
    print(json.dumps(report, indent=2))
