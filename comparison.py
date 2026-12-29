"""Describe a single interactive pair without a judge call or storing its text."""
from fractions import Fraction
import re


def _number(text):
    # No substring matching. Units, prose, grouped digits and estimates need review.
    text = text.strip()
    if len(text) > 700 or not re.fullmatch(
            r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+|[0-9]+/[0-9]+)", text):
        return None
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError):
        return None


def _usage(calls):
    return dict(calls=len(calls), tokens=sum(item["tokens"] for item in calls),
                truncated=any(item["truncated"] for item in calls))


def compare_answers(result, validator=None):
    raw = result["raw"]
    answer = result["answer"]
    baseline = _usage([call for call in result["usage"] if call["role"] == "baseline"])
    enhanced = _usage([call for call in result["usage"] if call["role"] != "baseline"])
    pair = dict(raw=baseline, enhanced=enhanced, outcome="ungraded", scope="none")
    if baseline["truncated"] or enhanced["truncated"]:
        pair["detail"] = "Output limit reached. Comparison withheld."
    elif result["route"] == "Literal JSON":
        from literal_json import compare_copy
        outcome, changed = compare_copy(answer, raw)
        detail = "Compared against literals in the question. Object key order is ignored."
        if changed:
            label = "Zero-based indexes" if isinstance(changed[0], int) else "Fields"
            detail = label + " with different types or values · " + ", ".join(map(str, changed))
        pair.update(scope="literal_json", outcome=outcome, differences=changed, detail=detail)
    elif validator:
        baseline["passed"] = not validator.errors(raw)
        enhanced["passed"] = not validator.errors(answer)
        pair["scope"] = "structure"
        pair["outcome"] = {
            (False, True): "enhanced_only", (True, False): "raw_only",
            (False, False): "neither", (True, True): "both",
        }[baseline["passed"], enhanced["passed"]]
        pair["detail"] = "Only the detected structure was checked. Content remains unverified."
    elif result["route"] in {"Calculator", "Time interval", "List arithmetic", "Discount"}:
        left, right = _number(raw), _number(answer)
        if left is not None and right is not None:
            pair.update(scope="numeric", outcome="agree" if left == right else "disagree",
                        detail="Exact value compared with the local tool. Check the interpretation.")
        else:
            pair["detail"] = "A plain number or fraction is required for an exact comparison."
    else:
        pair["detail"] = "No automatic check for this pair. Review the answers side by side."
    return pair
