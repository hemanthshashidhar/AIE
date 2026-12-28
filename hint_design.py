"""E03 v1. Prepare a fixed one-call comparison with no provider or grading data in prompts."""
import hashlib
from itertools import permutations
import json
from pathlib import Path
from random import Random
from types import SimpleNamespace

from engine import solve

ARMS = ("raw", "standard", "guided")
SUFFIX = "\nReply with the single capital letter A, B or C only."
DATA_ID = "e5cd7f4f6ce1685197e6f1c56a4494e56681e90c4e203e17a3f83846a051aab4"
DESIGN_ID = "d7bd606e7ee0e12ee9db779d2406f1b4b124785b341e6a5dc35f0ef9689a1a7b"


def cases():
    data = Path(__file__).with_name("hint_cases_v1.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != DATA_ID:
        raise ValueError("E03 cases changed")
    return json.loads(data)


class _Capture:
    remaining = 1

    def ask(self, prompt):
        self.prompt = prompt
        return SimpleNamespace(answer="?", tokens=0, model="capture", provider="offline")


def _prompt(question, profile, arm):
    if arm == "raw":
        return question
    capture = _Capture()
    guided = arm == "guided"
    result = solve(question, mode="direct", max_calls=1, session=capture, task_hints=guided)
    if (result["calls"] != 1 or result["route"] != "Model"
            or result.get("prompt_profile") != (profile if guided else None)):
        raise ValueError("Interactive prompt routing changed")
    return capture.prompt


def design():
    # Every order appears exactly once in the first six cases.
    rng = Random(2812)
    orders = list(permutations(ARMS))
    rng.shuffle(orders)
    orders.append(rng.choice(orders))
    jobs = []
    for (key, profile, request, _), order in zip(cases(), orders, strict=True):
        for arm in order:
            prompt = _prompt(request + SUFFIX, profile, arm)
            jobs.append(dict(id=key, arm=arm, prompt=prompt))
    encoded = json.dumps(jobs, ensure_ascii=False, sort_keys=True).encode()
    if hashlib.sha256(encoded).hexdigest() != DESIGN_ID:
        raise ValueError("E03 prompt or execution order changed")
    return jobs


def grade_choice(answer, truncated=False):
    label = answer.strip()
    if truncated:
        return "truncated"
    return label if label in ("A", "B", "C") else "invalid"


def preflight():
    jobs = design()
    return dict(mode="offline", questions=len(cases()), jobs=len(jobs),
                prompt_characters={arm:sum(len(j["prompt"]) for j in jobs if j["arm"] == arm)
                                   for arm in ARMS}, model_calls=0)


if __name__ == "__main__":
    print(json.dumps(preflight(), indent=2))
