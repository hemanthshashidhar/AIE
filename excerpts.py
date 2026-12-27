"""Extract a small, diverse set of literal sentences from local notes."""
from collections import Counter
from datetime import date
from math import sqrt
import re

from evidence import excluded
from knowledge import terms


def highlights(notes, *, today=None):
    today = today or date.today()
    candidates = []
    seen, counts, omitted = set(), Counter(), Counter()
    for line_number, line in enumerate(notes.splitlines(), 1):
        reason = excluded(line, today)
        if reason:
            omitted[reason] += 1
            continue
        for sentence in re.split(r"(?<=[.!?。！？])\s+", line):
            text = sentence.strip()
            if not text:
                continue
            if len(text) > 500:
                omitted["too long"] += 1
                continue
            key = " ".join(text.casefold().split())
            if key in seen:
                omitted["duplicate"] += 1
                continue
            seen.add(key)
            words = set(terms(text))
            if not words:
                omitted["no content terms"] += 1
                continue
            candidates.append((line_number, text, words))
            counts.update(words)

    # Discount words already represented. Break ties by original position.
    chosen, covered = [], set()
    capacity = 1200
    for _ in range(4):
        best, score = None, 0
        for index, (_, text, words) in enumerate(candidates):
            if index in chosen or len(text) > capacity:
                continue
            gain = sum(min(counts[word], 4) for word in words - covered)
            value = gain / sqrt(len(words))
            if value > score:
                best, score = index, value
        if best is None:
            break
        chosen.append(best)
        _, text, words = candidates[best]
        covered.update(words)
        capacity -= len(text)

    docs = []
    for i in sorted(chosen):
        number, text, _ = candidates[i]
        docs.append(dict(label=f"Line {number}", line=number, kind="note", text=text))
    return docs, len(candidates), dict(omitted)
