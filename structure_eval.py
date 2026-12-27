"""Deterministic replay of common JSON mistakes. No provider, user data or cost estimates."""
from collections import Counter
import json
from random import Random
from types import SimpleNamespace

from engine import solve
from policy import infer

FENCE = chr(96)*3


def fixtures():
    rng = Random(271227)
    for _ in range(25):
        x, y = rng.randrange(1,99), rng.randrange(1,99)
        city = rng.choice(("ಬೆಂಗಳೂರು","Mysuru","Hampi","ಬೀದರ್"))
        for request, value, wrong_shape, wrong_value in (
            ("Return JSON with only keys city and count.", {"city":city,"count":x},
             {"city":city,"count":x,"extra":y}, {"city":city,"count":x+1}),
            ("Return a JSON array of 2 integers.", [x,y], [True,y], [x+1,y]),
            ("Return a JSON array of 2 strings.", [city,str(x)], [city], [city,str(x+1)]),
        ):
            if isinstance(value, dict):
                request = f"City is {city}. Count is {x}. " + request
            else:
                request = f"In order, use {value[0]} followed by {value[1]}. " + request
            canonical = json.dumps(value, ensure_ascii=False)
            invalid = json.dumps(wrong_shape)
            mismatch = json.dumps(wrong_value)
            for kind, first, second in (
                ("valid", canonical, "unused"),
                ("fenced", FENCE+"json\n"+canonical+"\n"+FENCE, canonical),
                ("plain_fence", FENCE+"\n"+canonical+"\n"+FENCE, canonical),
                ("extra_prose", "Here you go: "+canonical, canonical),
                ("wrong_shape", invalid, canonical),
                ("twice_invalid", invalid, invalid),
                ("wrong_value", mismatch, "unused"),
                ("repair_fenced", "invalid", FENCE+"\n"+canonical+"\n"+FENCE),
            ):
                yield kind, request, canonical, first, second


class Playback:
    def __init__(self, first, second):
        self.remaining = 2
        self.replies = iter((first,second))

    def ask(self, prompt):
        self.remaining -= 1
        return SimpleNamespace(model="fixture", provider="local", tokens=0, answer=next(self.replies))


def evaluate():
    """Compare the same validator with and without fence normalization."""
    counts = Counter()
    wrong_but_valid = Counter()
    for kind, request, expected, first, second in fixtures():
        errors = infer(request).errors
        control = second if errors(first) else first
        replay = Playback(first, second)
        result = solve(request, session=replay, max_calls=2)
        # Exact target text was fixed independently of the validator.
        a, b = control == expected, result["answer"] == expected
        counts.update(dict(pairs=1, raw_exact=int(first==expected),
                           control_calls=1+bool(errors(first)), enhanced_calls=result["calls"],
                           control_exact=int(a), enhanced_exact=int(b),
                           wins=int(b and not a), losses=int(a and not b),
                           invalid_final=int(not result["format_valid"])))
        if result["format_valid"] and not b:
            wrong_but_valid[kind] += 1
    return dict(mode="synthetic", **counts, valid_but_wrong=dict(wrong_but_valid))


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
