"""Restricted arithmetic tool calls. A model can select operations but never literals."""
from fractions import Fraction
import json
import operator
import re

from calculations import format_value

_OPERATORS = {"add":operator.add, "sub":operator.sub, "mul":operator.mul, "div":operator.truediv}
_LITERAL = re.compile(r"(?<![\w.,+/-])(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,8})?%?(?!\w|[.,]\d)")


def operands(question):
    """Allow explicit unsigned decimal quantities and literal percentages only."""
    if re.search(r"[+\-−/]\s*\d|\d\s*[/:–-]\s*\d|\d\s+%|\b(?:percent|percentage)\b", question, re.I):
        return []
    matches = list(_LITERAL.finditer(question))
    if not 2 <= len(matches) <= 8 or re.search(r"\d|%", _LITERAL.sub("", question)):
        return []
    return [m[0] for m in matches]


def evaluate(inputs, raw):
    """Validate a short dependency graph and compute its final result exactly."""
    if not isinstance(raw, str) or len(raw) > 1500:
        raise ValueError("Invalid tool output")
    try:
        plan = json.loads(raw)
    except (ValueError, RecursionError):
        raise ValueError("Expected a JSON array") from None
    if plan == []:
        return None
    if not isinstance(plan, list) or not 1 <= len(plan) <= 6:
        raise ValueError("Use one to six steps")
    values = {f"n{i}":Fraction(s.rstrip("%")) / (100 if s.endswith("%") else 1)
              for i,s in enumerate(inputs)}
    used, steps = set(), []
    for i, step in enumerate(plan):
        if (not isinstance(step,list) or len(step)!=3 or not all(isinstance(x,str) for x in step)
                or step[0] not in _OPERATORS or any(k not in values for k in step[1:])):
            raise ValueError("Unknown operation or reference")
        op, left, right = step
        a, b = values[left], values[right]
        if op == "div" and not b:
            raise ValueError("Zero denominator")
        answer = _OPERATORS[op](a, b)
        if max(answer.numerator.bit_length(), answer.denominator.bit_length()) > 512:
            raise ValueError("Intermediate value too large")
        name = f"s{i}"
        values[name] = answer
        used.update((left, right))
        steps.append(dict(name=name, operation=op, depends_on=[left,right], value=format_value(answer)))
    if used != set(values) - {steps[-1]["name"]}:
        raise ValueError("Every input and intermediate result must contribute")
    return steps


def request_plan(question, inputs, generate, budget):
    prompt = (
        "Translate the numeric question into a JSON array of arithmetic steps. "
        'Each step is ["operation","left","right"]. Use add, sub, mul or div only. '
        "Reference supplied numbers as n0, n1, ... and earlier results as s0, s1, ... "
        "in order. Percentages are already divided by 100. Use every number. "
        "The final step must answer the question. Maximum six steps. "
        "If ambiguous, unsupported or unrelated, return []. No other output.\n" +
        json.dumps({"question": question, "numbers":{f"n{i}":v for i,v in enumerate(inputs)}},
                   ensure_ascii=False))
    for i in range(min(2,budget)):
        raw = generate(prompt, "math planner" if not i else "math repair")
        try:
            return evaluate(inputs, raw)
        except ValueError as error:
            prompt += "\nInvalid plan. " + str(error) + ". Return a corrected array or []."
    return None
