"""AIE development harness. CLI never contacts a provider."""
import argparse
import json
from threading import Lock
import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from time import perf_counter

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import httpx


@dataclass(frozen=True)
class Reply:
    answer: str
    model: str
    provider: str
    tokens: int
    cost: Decimal
    seconds: float
    truncated: bool = False


MAX_OUTPUT = 128


class CallLimit:
    """Share one counter across the run. Failed requests consume an attempt."""

    def __init__(self, limit: int):
        if type(limit) is not int or limit < 0:
            raise ValueError("Expected a nonnegative call limit")
        self._remaining = limit
        self._lock = Lock()

    def reserve(self):
        with self._lock:
            if not self._remaining:
                raise RuntimeError("Call limit reached")
            self._remaining -= 1


def estimate(calls: int, input_tokens: int, input_rate: Decimal,
             output_rate: Decimal) -> Decimal:
    """Token-only scenario in USD at the configured output limit."""
    if any(type(n) is not int or n < 0 for n in (calls, input_tokens)):
        raise ValueError("Invalid counts")
    if any(not rate.is_finite() or rate < 0 for rate in (input_rate, output_rate)):
        raise ValueError("Invalid price")
    return calls * (input_tokens * input_rate + MAX_OUTPUT * output_rate) / 1_000_000


def parse_cost(value) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, Decimal, str)):
        raise ValueError("Missing or invalid cost")
    if not re.fullmatch(r"[0-9]+(?:[.][0-9]+)?(?:[Ee][+-]?[0-9]+)?", str(value)):
        raise ValueError("Invalid cost")
    cost = Decimal(value)
    if not cost.is_finite() or cost < 0:
        raise ValueError("Invalid cost")
    return cost


class BilledFailure(ValueError):
    """A known charge must survive an unusable completion."""

    def __init__(self, cost: Decimal):
        super().__init__("Invalid completion after metering")
        self.cost = cost


def decode_reply(data, elapsed):
    usage = data["usage"]
    cost = parse_cost(usage["cost"])
    try:
        count = usage["total_tokens"]
        answer = data["choices"][0]["message"]["content"]
        model, provider = data["model"], data["provider"]
        if type(count) is not int or count < 0 or not all(
            isinstance(s, str) and s.strip() for s in (answer, model, provider)
        ):
            raise ValueError
    except (TypeError, KeyError, IndexError, ValueError):
        raise BilledFailure(cost) from None
    return Reply(answer, model, provider, count, cost, elapsed,
                 truncated=data["choices"][0].get("finish_reason") == "length")


def completion(client: "httpx.Client", key: str, model: str, prompt: str,
               *, provider: str, budget: CallLimit) -> Reply:
    """Single call adapter. The caller is responsible for budget authorization."""
    if not all(x.strip() for x in (key, model, prompt, provider)):
        raise ValueError("Missing key, model, prompt or provider")
    budget.reserve()
    start = perf_counter()
    response = client.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": model, "messages": [{"role": "user", "content": prompt}],
              "temperature": 0, "max_tokens": MAX_OUTPUT,
              "provider": {"only": [provider], "allow_fallbacks": False}},
        timeout=20, follow_redirects=False,
    )
    response.raise_for_status()
    data = response.json(parse_float=Decimal)
    return decode_reply(data, perf_counter()-start)


def grade(category: str, expected: str, answer: str) -> bool:
    if category == "math":
        answer = answer.strip()
        return bool(re.fullmatch(r"[+-]?[0-9]+(?:[.][0-9]+)?", answer)) and (
            Decimal(answer) == Decimal(expected))
    if category in {"format", "context"}:
        return answer == expected
    raise ValueError("Unknown category")


def load_cases():
    path = Path(__file__).with_name("dev.json")
    cases = json.loads(path.read_text(encoding="utf8"))
    if len({c["prompt"] for c in cases}) != len(cases):
        raise ValueError("Duplicate prompt")
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Offline benchmark preflight")
    parser.add_argument("--estimate", nargs=3, metavar=("INPUT_TOKENS", "INPUT_USD_M", "OUTPUT_USD_M"))
    args = parser.parse_args()
    cases = load_cases()
    if args.estimate:
        from decimal import DecimalException
        tokens, in_rate, out_rate = args.estimate
        try:
            price = estimate(len(cases), int(tokens), Decimal(in_rate), Decimal(out_rate))
        except (ValueError, DecimalException):
            parser.error("Expected nonnegative input count and finite nonnegative prices")
        print(f"Scenario only | {len(cases)} planned calls | {MAX_OUTPUT} output tokens each | USD {price:f}")
    for case in cases:
        if not grade(case["category"], case["expected"], case["expected"]):
            raise ValueError(case["id"])
    print(f"Offline only | {len(cases)} grading fixtures loaded | 0 API calls")
