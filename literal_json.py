"""Bounded, whole-request projection of explicit literals into flat JSON."""
import json
import re
import unicodedata

from policy import infer


def _value(text, kind):
    if not 1 <= len(text) <= 100:
        raise ValueError
    if text.startswith('"'):
        value = json.loads(text)
        if not isinstance(value, str) or kind == "integer" or not value.isprintable():
            raise ValueError
        return value
    if re.fullmatch(r"-?(?:0|[1-9][0-9]{0,14})", text):
        return text if kind == "string" else int(text)
    if kind == "string" and re.fullmatch(r"[0-9]{1,30}", text):
        return text
    # Bare strings must be single words. Quote multiword values and JSON keywords.
    if (kind == "integer" or not text[0].isalpha()
            or text.casefold() in {"true","false","null","unknown","missing","none","nan","infinity"}
            or not all(c.isalpha() or unicodedata.category(c).startswith("M") for c in text)):
        raise ValueError
    return text


def _record(source, spec):
    if not spec.exact_keys or not 1 <= len(spec.keys) <= 12:
        return None
    fields = {}
    for clause in re.split(r"\.\s+", source):
        match = re.fullmatch(r"([\w-]{1,60})\s+(?:is|=)\s+(.+)", clause, re.I)
        if not match or match[1].casefold() in fields:
            return None
        fields[match[1].casefold()] = _value(match[2], "")
    names = {key.casefold() for key in spec.keys}
    if len(names) != len(spec.keys) or fields.keys() != names:
        return None
    return {key:fields[key.casefold()] for key in spec.keys}


def project(question):
    """Return a JSON string or abstain. Never infer values from examples or history."""
    if len(question) > 4000 or "json" not in question.lower():
        return None
    parts = re.split(r"\.\s+(?=(?:return|output|provide)\s+)", question.strip(), flags=re.I)
    if len(parts) != 2:
        return None
    source, instruction = parts
    spec = infer(instruction)
    if not spec or spec.words is not None:
        return None
    try:
        if spec.shape == "array" and spec.item_type in ("string", "integer"):
            match = re.fullmatch(r"in order,\s+use\s+(.+)", source, re.I)
            if not match or not spec.count or spec.count > 12 or not re.fullmatch(
                    r"(?:return|output|provide) (?:a )?JSON array of (?:exactly )?\d+ (?:integer|string)s?\.?",
                    instruction, re.I):
                return None
            items = re.split(r"\s+followed by\s+", match[1], flags=re.I)
            if len(items) != spec.count:
                return None
            data = [_value(v, spec.item_type) for v in items]
        elif spec.shape == "object" and re.fullmatch(
                r"(?:return|output|provide) (?:a )?JSON(?: object)? with (?:only|exactly) "
                r"(?:(?:the|these) )?keys?:? [\w, -]+\.?", instruction, re.I):
            data = _record(source, spec)
            if not data:
                return None
        else:
            return None
    except (ValueError, RecursionError):
        return None
    answer = json.dumps(data, ensure_ascii=False)
    return None if spec.errors(answer) else answer


def compare_copy(reference, candidate):
    """Compare flat JSON by type and value, without exposing candidate values."""
    from policy import Contract
    if Contract("json").errors(candidate):
        return "invalid_json", []
    expected, actual = json.loads(reference), json.loads(candidate)
    if type(actual) is not type(expected):
        return "different_shape", []
    if isinstance(expected, list):
        if len(actual) != len(expected):
            return "different_shape", []
        keys = range(len(expected))
    else:
        if expected.keys() != actual.keys():
            return "different_shape", []
        keys = expected.keys()
    changed = [k for k in keys if type(expected[k]) is not type(actual[k]) or expected[k] != actual[k]]
    return ("different_values" if changed else "same_values"), changed
