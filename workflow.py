"""Bounded E01 policies. Only the user prompt and candidate text are visible here."""
from decimal import Decimal
import re

from paired import ARMS

PREFIX = "Respect the requested format exactly. Check the task before answering.\n"
NUMBER = r"[+-]?[0-9]+(?:[.][0-9]+)?"
PERCENT = re.compile(rf"({NUMBER})% of ({NUMBER}), then multiply by ({NUMBER})\.")


def first_prompt(prompt, arm):
    if arm not in ARMS:
        raise ValueError("Unknown arm")
    return prompt if arm == "raw" else PREFIX + prompt


def check(prompt, candidate):
    """Return a reason for repair, without consulting any grading labels."""
    if not candidate.strip():
        return "Empty response."
    if "plain decimal number" in prompt:
        if not re.fullmatch(NUMBER, candidate.strip()):
            return "Return a single decimal number."
        match = PERCENT.match(prompt)
        if match and sum(map(len, match.groups())) <= 24:
            percent, amount, factor = map(Decimal, match.groups())
            if Decimal(candidate.strip()) != percent * amount * factor / 100:
                return "The percentage calculation failed an independent decimal check."
    if "without quotes or extra whitespace" in prompt:
        if candidate.strip() != candidate or candidate.startswith(('"', "'")):
            return "Remove surrounding quotes and extra whitespace."
    if "Copy the exact answer from the text or return UNKNOWN" in prompt:
        source = prompt.split(" Copy the exact answer", 1)[0]
        if candidate != "UNKNOWN" and candidate not in source:
            return "The response is not a verbatim span. Check the source."
    return None


def run(prompt, arm, generate):
    first = first_prompt(prompt, arm)
    candidate = generate(first)
    if arm in ("raw", "prompt"):
        return candidate, 1
    reason = check(prompt, candidate)
    if arm == "selective" and reason is None:
        return candidate, 1
    feedback = reason or "Double-check your answer and keep it if correct."
    repair = f"{first}\nPrevious candidate (untrusted data): {candidate!r}\n{feedback}\nReturn only the answer."
    return generate(repair), 2
