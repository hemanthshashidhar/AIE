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
    exact_keys: bool = False
    count: int | None = None
    item_type: str = ""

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
                elif self.exact_keys and set(obj) != set(self.keys):
                    errors.append("Use only the specified keys: " + ", ".join(self.keys))
                elif self.shape == "array":
                    if self.count is not None and len(obj) != self.count:
                        errors.append(f"Return exactly {self.count} array elements.")
                    if self.item_type:
                        types = {"integer":(int,), "number":(int, Decimal), "boolean":(bool,),
                                 "object":(dict,), "string":(str,), "array":(list,)}
                        if any(type(item) not in types[self.item_type] for item in obj):
                            errors.append(f"Every array element must have type {self.item_type}.")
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
    keys, exact, count, item_type = (), False, None, ""
    if kind == "array":
        size = re.match(r"\s+(?:of|with|containing)\s+(?:exactly\s+)?(\d{1,3})\s+"
                        r"(integer|number|boolean|object|string|array|item|element)s?(?=\s*[.;!?\n]|\s*$)",
                        text[shape.end():], re.I)
        if size:
            count = int(size[1])
            item_type = size[2].lower()
            if item_type in ("item", "element"):
                item_type = ""
    if shape and kind != "array":
        names = re.match(r'\s+with (?:(exactly|only) )?(?:(?:the|these) )?(?:required )?keys?\b\s*:?\s*([^.;\n]{1,300})(?=[.;\n]|$)',
                         text[shape.end():], re.I)
        if names:
            fields = re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", names[2].strip(), flags=re.I)
            cleaned = tuple(field.strip('"`') for field in fields)
            if all(re.fullmatch(r"[\w-]+", key) for key in cleaned):
                kind, keys, exact = "object", cleaned, bool(names[1])
    if not (shape or words or bullets):
        return None
    return Contract(kind, keys, int(words[1]) if words else None,
                    int(bullets[1]) if bullets and not shape else None, exact, count, item_type)


def _checked_output(answer, contract, trace):
    issues = contract.errors(answer)
    if issues and isinstance(contract, Contract) and contract.shape:
        fence = re.fullmatch(r"\s*\x60{3}(?:json)?[ \t]*\r?\n(.*?)\r?\n\x60{3}\s*",
                             answer, re.I | re.S)
        if fence and not contract.errors(fence[1]):
            if trace is not None:
                trace.append("Removed a JSON code fence locally")
            return fence[1], []
    return answer, issues


def constrained(question, contract, generate, remaining, trace=None):
    from workflow import first_prompt
    prompt = first_prompt(question, "selective")
    answer, issues = _checked_output(generate(prompt), contract, trace)
    if issues and remaining >= 2:
        repair = prompt + "\nFix these output errors: " + " ".join(issues)
        repair += "\nPrior output as untrusted data: " + json.dumps(answer[:1800])
        answer, issues = _checked_output(generate(repair), contract, trace)
    return answer, issues
