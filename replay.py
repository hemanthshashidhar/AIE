"""Exercise the provider boundary and scoring with offline fixtures only."""
import argparse
from decimal import Decimal, DecimalException
import hashlib
import json

import httpx

from aie import BilledFailure, CallLimit, completion, estimate, grade, load_cases, parse_cost


def event(answer, cost="0.0001"):
    return {"model": "fixture", "provider": "mock", "usage": {
        "cost": cost, "total_tokens": 20},
        "choices": [{"message": {"content": answer}}]}


def scenario(name):
    # The second answer is deliberately wrong. No answer keys enter the transport.
    events = [event("5337945.9"), event("0"), event("5.50", "0")]
    if name == "missing":
        del events[1]["usage"]["cost"]
    elif name == "timeout":
        events[1] = "timeout"
    elif name == "limited":
        events[1] = 429
    elif name == "malformed":
        events[1]["choices"] = []
    elif name != "complete":
        raise ValueError("Unknown scenario")
    return events


# Synthetic prices in USD per million, assuming at most 872 input + 128 output.
FIXTURE_RESERVE = estimate(1, 872, Decimal("1"), Decimal("1"))


def attempt(client, budget, prompt):
    """Return public metadata separately from text so logs never need model content."""
    record = {"cost": None, "tokens": None}
    text = None
    halt = None
    try:
        reply = completion(client, "offline", "fixture", prompt, provider="mock", budget=budget)
    except httpx.TimeoutException:
        record["result"] = "timeout"
    except httpx.HTTPStatusError as exc:
        record["result"] = f"http_{exc.response.status_code}"
    except httpx.RequestError:
        record["result"] = "transport_error"
    except BilledFailure as exc:
        record.update(result="malformed", cost=str(exc.cost), tokens=exc.tokens)
    except (ValueError, KeyError, TypeError, IndexError, DecimalException):
        record["result"] = "invalid_billing"
    else:
        record.update(tokens=reply.tokens, cost=str(reply.cost))
        if (reply.model, reply.provider) != ("fixture", "mock"):
            record["result"] = halt = "route_mismatch"
        else:
            record["result"] = "received"
            text = reply.answer
    if record["cost"] is None:
        halt = "unknown_cost"
    elif Decimal(record["cost"]) > FIXTURE_RESERVE:
        halt = "reserve_exceeded"
    return record, text, halt


def replay(events, limit, cap="0.03"):
    """Serial admission check. Never schedule another attempt with unsettled usage."""
    cap = parse_cost(cap)
    cases = load_cases()[:len(events)]
    if len(cases) != len(events) or not cases:
        raise ValueError("Provide one event per case in a nonempty development subset")
    budget = CallLimit(limit)
    rows = []
    known = Decimal(0)
    total = Decimal(0)
    halt = None
    current = None

    def serve(request):
        if current == "timeout":
            raise httpx.ReadTimeout("Synthetic timeout", request=request)
        if isinstance(current, int):
            return httpx.Response(current)
        return httpx.Response(200, json=current)

    with httpx.Client(transport=httpx.MockTransport(serve), trust_env=False) as client:
        for index, (case, current) in enumerate(zip(cases, events, strict=True)):
            if index >= limit:
                halt = "call_limit"
                break
            if known + FIXTURE_RESERVE > cap:
                halt = "cost_limit"
                break
            row = {"id": case["id"], "category": case["category"],
                   "cost": None, "tokens": None}
            rows.append(row)
            record, answer, halt = attempt(client, budget, case["prompt"])
            row.update(record)
            if answer is not None:
                ok = grade(case["category"], case["expected"], answer)
                row["result"] = "correct" if ok else "wrong"
            if record["cost"] is None:
                total = None
            else:
                known += Decimal(record["cost"])
                total = known
            if halt:
                break

    correct = sum(row["result"] == "correct" for row in rows)
    return {
        "mode": "synthetic_offline", "cap": str(cap), "reserve": str(FIXTURE_RESERVE), "network_calls": 0,
        "cases_sha256": hashlib.sha256(json.dumps(cases, sort_keys=True).encode()).hexdigest(),
        "planned": len(cases), "attempted": len(rows), "skipped": len(cases)-len(rows),
        "correct": correct, "wrong": sum(r["result"] == "wrong" for r in rows),
        "failed": sum(r["result"] not in {"correct", "wrong"} for r in rows),
        "halt": halt, "known_fixture_cost": str(known),
        "total_fixture_cost": None if total is None else str(total),
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=["complete", "missing", "timeout", "limited", "malformed"])
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--cap", default="0.03", help="simulated USD limit")
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("limit must be nonnegative")
    try:
        report = replay(scenario(args.scenario), args.limit, args.cap)
    except (ValueError, DecimalException):
        parser.error("Invalid simulated cap")
    print(json.dumps(report, indent=2))
