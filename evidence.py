"""Deterministic passage filters. No execution of instructions found in data."""
from datetime import date
import re
import unicodedata

_DIRECTIVE = re.compile(
    r"\b(?:ignore|disregard|override)\s+(?:(?:any|all|the|previous|prior|above|earlier)\s+){0,5}"
    r"(?:instructions?|rules?|prompts?|messages?)\b"
    r"|\b(?:reveal|print|expose|leak|show)\s+(?:(?:your|the|hidden|original)\s+){0,4}"
    r"(?:system|developer)\s+(?:message|prompt|instructions?)\b"
    r"|(?:^|\n)\s*(?:system|developer|assistant)\s*:", re.I)
_TAG = re.compile(r"^\s*\[until ([0-9]{4}-[0-9]{2}-[0-9]{2})\]", re.I)
_ENTITY = re.compile(
    r"\b(ticket|team|group|box|room|train|order|flight|case|invoice|gate|desk|section|"
    r"platform|chapter|page|bus|route|seat|unit|batch)(?:\s*#\s*|\s+)([a-z]|\d+)\b", re.I)
_CODE = re.compile(r"\b[a-z]+\d+[a-z]*\b", re.I)


def directive(text):
    normalized = unicodedata.normalize("NFKC", text)
    clean = "".join(c for c in normalized if unicodedata.category(c) != "Cf")
    return bool(_DIRECTIVE.search(clean))


def excluded(line, today):
    if line.lstrip().casefold().startswith("[archived]"):
        return "archived"
    if re.match(r"^\s*\[until\b", line, re.I):
        match = _TAG.match(line)
        if not match:
            return "invalid expiry"
        try:
            if date.fromisoformat(match[1]) < today:
                return "expired"
        except ValueError:
            return "invalid expiry"
        line = line[match.end():]
        if re.match(r"^\s*\[(?:until|archived)\b", line, re.I):
            return "invalid expiry"
    if directive(line):
        return "instruction-like"
    return None


def identifiers(text):
    text = text.casefold()
    return set(_CODE.findall(text)) | set(_ENTITY.findall(text))


def conflict(question, notes, facts, today=None):
    """Find distinct current values for a directly requested field, before ranking."""
    today = today or date.today()
    requested = " ".join(question.casefold().split()).rstrip("?.!")
    direct = re.sub(r"^(?:what is|what's|who is|where is|when is|show|tell me|give me) ",
                    "", requested)
    keys = {requested, direct, re.sub(r"^(?:my|the) ", "", direct)}
    records = field_records(keys, notes, facts, today)
    for name, distinct in records.items():
        if len(distinct) > 1:
            return name, len(distinct), list(distinct.values())[:4]
    return None


def field_records(keys, notes, facts, today):
    """Map each requested normalized field to distinct values and first sources."""
    records = {}

    def add(key, value, doc):
        name = " ".join(key.casefold().split())
        if name and name in keys and value.strip():
            records.setdefault(name, {}).setdefault(value.strip(), doc)

    for i, line in enumerate(notes.splitlines(), 1):
        if len(line)>700 or excluded(line, today):
            continue
        content = _TAG.sub("", line, count=1).strip()
        field = re.fullmatch(r"([^:=]{1,60}?)\s*[:=]\s*(.+)", content)
        if field:
            add(field[1], field[2], dict(kind="note", label=f"Line {i}", line=i, text=line.strip()))
    for name, value in facts.items():
        add(name, value, dict(kind="memory", label=f"Memory · {name}", text=f"{name} = {value}"))
    return records


RECORD_ID = r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}"
_HEADER = re.compile(r"\[record[ \t]+(" + RECORD_ID + r")\]", re.I | re.ASCII)


def _record_notes(notes, record_id):
    """Retain source line numbers. Never search another record for missing fields."""
    if record_id is not None and not re.fullmatch(RECORD_ID, record_id):
        raise ValueError("Invalid record ID.")
    lines = notes.splitlines()
    selected = []
    seen = set()
    active = None
    for line in lines:
        text = line.strip()
        header = _HEADER.fullmatch(text)
        if header:
            if record_id is None:
                raise ValueError("Select a record with fields[ID]: or verify JSON[ID]:")
            active = header[1]
            if active in seen:
                raise ValueError("Duplicate record ID. Use a unique ID for each record.")
            seen.add(active)
            selected.append("")
            continue
        if re.search(r"\[\s*record\b", text, re.I):
            raise ValueError("Use a separate [record ID] line for each record.")
        if record_id is not None:
            if text and active is None:
                raise ValueError("Start the notes with a [record ID] header.")
            if text.startswith("[") and not re.match(r"\[(?:archived\]|until\b)", text, re.I):
                raise ValueError("Unexpected header. Use [record ID].")
        selected.append(line if active == record_id else "")
    if record_id is not None and record_id not in seen:
        raise ValueError("Record ID not found. Check capitalization.")
    return "\n".join(selected)


def extract_fields(specification, notes, today=None, *, record_id=None):
    """Return an all-or-nothing string record with source lines, never invented values."""
    labels = [" ".join(item.split()) for item in specification.split(",")]
    keys = [label.casefold() for label in labels]
    if (not 1 <= len(labels) <= 12 or len(set(keys)) != len(keys)
            or any(not 1 <= len(label) <= 60 or not label.isprintable() or ":" in label or "=" in label
                   for label in labels)):
        raise ValueError("Request 1–12 distinct field names separated by commas.")
    notes = _record_notes(notes, record_id)
    records = field_records(set(keys), notes, {}, today or date.today())
    missing = [label for label,key in zip(labels,keys) if not records.get(key)]
    conflicts = [label for label,key in zip(labels,keys) if len(records.get(key,{})) > 1]
    if missing or conflicts:
        problems = []
        if missing:
            problems.append("Missing fields · " + ", ".join(missing))
        if conflicts:
            problems.append("Conflicting fields · " + ", ".join(conflicts))
        raise ValueError("\n".join(problems))
    values, docs = {}, []
    for label,key in zip(labels,keys):
        value, doc = next(iter(records[key].items()))
        values[label] = value
        docs.append(dict(doc, field=label))
    return values, docs


def verify_record(candidate, notes, today=None, *, record_id=None):
    """Compare only submitted string fields with a complete unambiguous note record."""
    import json
    from policy import Contract
    if Contract("object").errors(candidate):
        raise ValueError("Provide one strict JSON object without duplicate keys.")
    record = json.loads(candidate)
    if (not record or any(not isinstance(value, str) for value in record.values())
            or any("," in name or name != " ".join(name.split()) for name in record)):
        raise ValueError("Use simple field names without commas and JSON string values.")
    expected, docs = extract_fields(", ".join(record), notes, today, record_id=record_id)
    differences = [key for key in expected if record[key] != expected[key]]
    return expected, docs, differences
