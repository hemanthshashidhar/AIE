"""Read local AIE attempt journals. No credentials, HTTP or automatic retry."""
import argparse
from decimal import Decimal, localcontext
import json

from aie import parse_cost


def _unique(pairs):
    fields = dict(pairs)
    if len(pairs) != len(fields):
        raise ValueError("Duplicate journal field")
    return fields


def _event(stream):
    line = stream.readline(8193)
    if not line:
        return None
    if len(line) > 8192 or not line.endswith("\n"):
        raise ValueError("Oversized or incomplete journal entry")
    row = json.loads(line, object_pairs_hook=_unique, parse_float=Decimal)
    if not isinstance(row, dict) or type(row.get("attempt")) is not int:
        raise ValueError("Invalid attempt")
    return row


def attempts(path):
    """Each start has exactly one matching closure, except a possible interrupted tail."""
    with open(path, encoding="utf8", newline="") as stream:
        index = 0
        while (start := _event(stream)) is not None:
            index += 1
            if (index > 540 or start["attempt"] != index or start.get("state") != "started"
                    or "cost" in start or "tokens" in start):
                raise ValueError("Unexpected attempt sequence")
            end = _event(stream)
            if end is None:
                yield index, "pending", None, None
                return
            if end["attempt"] != index or end.get("state") not in ("ok", "failed"):
                raise ValueError("Mismatched attempt")
            tokens = end.get("tokens")
            if tokens is not None and (type(tokens) is not int or not 0 <= tokens <= 10_000_000):
                raise ValueError("Invalid token count")
            cost = None
            if end.get("cost") is not None:
                cost = parse_cost(end["cost"])
                if cost and (cost.as_tuple().exponent < -60 or cost.adjusted() > 30):
                    raise ValueError("Cost outside supported precision")
            yield index, end["state"], cost, tokens
        if not index:
            raise ValueError("Empty journal")


def usage(path):
    closed, known_tokens = 0, 0
    unresolved, failed, unknown, charged, missing_tokens = [], [], [], [], []
    with localcontext() as ctx:
        ctx.prec = 100
        subtotal = Decimal(0)
        for i, state, cost, tokens in attempts(path):
            if state == "pending":
                unresolved.append(i)
                continue
            closed += 1
            if state == "failed":
                failed.append(i)
            if cost is None:
                unknown.append(i)
            elif cost:
                subtotal += cost
                charged.append(i)
            if tokens is None:
                missing_tokens.append(i)
            else:
                known_tokens += tokens
    return dict(closed=closed, unresolved=unresolved, failed=failed, unknown_cost=unknown,
                known_cost_usd=str(subtotal), total_cost_usd=None if unknown or unresolved else str(subtotal),
                charged=charged, known_tokens=known_tokens, missing_tokens=missing_tokens,
                total_tokens=None if missing_tokens or unresolved else known_tokens,
                needs_attention=bool(unresolved or failed or unknown or charged or missing_tokens))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal")
    try:
        report = usage(parser.parse_args().journal)
    except (OSError, ValueError, TypeError, ArithmeticError, RecursionError):
        parser.error("Unreadable or inconsistent attempt journal. Check usage before retrying.")
    print(json.dumps(report, indent=2))
    raise SystemExit(int(report["needs_attention"]))
