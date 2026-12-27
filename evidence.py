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
