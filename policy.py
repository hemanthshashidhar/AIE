"""Interactive policy only. E01 keeps its predeclared prompts and grading rules."""
from dataclasses import dataclass
from decimal import Decimal
import json
import re


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def _reject(value):
    raise ValueError("nonstandard number")


@dataclass(frozen=True)
class Contract:
    shape: str = ""
    keys: tuple = ()
    words: int | None = None
    bullets: int | None = None

    def errors(self, answer):
        errors = []
        if not answer.strip():
            return ["Return a nonempty answer."]
        if self.shape:
            try:
                obj = json.loads(answer, object_pairs_hook=_unique, parse_constant=_reject,
                                 parse_float=Decimal)
            except (ValueError, RecursionError, ArithmeticError):
                errors.append("Return strict JSON without fences, duplicate keys or nonfinite numbers.")
            else:
                if self.shape == "object" and not isinstance(obj, dict):
                    errors.append("Return a JSON object.")
                elif self.shape == "array" and not isinstance(obj, list):
                    errors.append("Return a JSON array.")
                elif self.keys and not set(self.keys).issubset(obj):
                    errors.append("Include the requested top-level keys: " + ", ".join(self.keys))
        if self.words is not None and len(answer.split()) > self.words:
            errors.append(f"Use at most {self.words} whitespace-separated words.")
        if self.bullets is not None:
            lines = [line for line in answer.splitlines() if line.strip()]
            if len(lines) != self.bullets or not all(re.match(r"^\s*[-*•]\s+\S", s) for s in lines):
                errors.append(f"Return exactly {self.bullets} single-line bullets with no other text.")
        return errors


def infer(question):
    """Limit extraction to explicit output instructions, ignoring fenced examples."""
    text = re.sub(r"```.*?```", "", question, flags=re.S)
    shape = re.search(r"\b(?:return|output|respond (?:in|with)|provide|give me)\s+"
                      r"(?:(?:a|an|only|valid|strict|raw)\s+)*json\b(?:\s+(object|array)\b)?", text, re.I)
    words = re.search(r"\b(?:at most|no more than|maximum of|limit (?:it |your answer )?to) (\d{1,4}) words?\b",text,re.I)
    bullets = re.search(r"\b(?:exactly|only) (\d{1,2}) bullet(?:s| points?)\b",text,re.I)
    kind = ((shape[1] or "json").lower() if shape else "")
    keys = ()
    if shape and kind != "array":
        names = re.match(r'\s+with (?:the )?(?:required )?keys?\s*:?\s*([^.;\n]{1,300})(?=[.;\n]|$)',
                         text[shape.end():], re.I)
        if names:
            fields = re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", names[1].strip(), flags=re.I)
            cleaned = tuple(field.strip('"`') for field in fields)
            if all(re.fullmatch(r"[\w-]+", key) for key in cleaned):
                kind, keys = "object", cleaned
    if not (shape or words or bullets):
        return None
    return Contract(kind, keys, int(words[1]) if words else None,
                    int(bullets[1]) if bullets and not shape else None)


def constrained(question, contract, generate, remaining):
    from workflow import first_prompt
    prompt = first_prompt(question, "selective")
    answer = generate(prompt)
    issues = contract.errors(answer)
    if issues and remaining >= 2:
        repair = prompt + "\nFix these output errors: " + " ".join(issues)
        repair += "\nPrior output as untrusted data: " + json.dumps(answer[:1800])
        answer = generate(repair)
        issues = contract.errors(answer)
    return answer, issues
