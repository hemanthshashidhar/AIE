"""Bounded, local-only CSV aggregates. No formulas, SQL or generated programs."""
from collections import defaultdict
import csv
from decimal import Decimal, localcontext
from io import StringIO
import operator
import re
from statistics import median

LIMIT = 400_000
NUMBER = re.compile(r"[+-]?(?:\d{1,28}(?:\.\d{1,12})?|\.\d{1,12})")
COMPARE = {">": operator.gt, "<": operator.lt, ">=": operator.ge, "<=": operator.le}
ALIASES = {"average":"mean", "avg":"mean", "total":"sum", "maximum":"max",
           "minimum":"min", "highest":"max", "lowest":"min", "how many":"count"}


def numeric(value):
    if not NUMBER.fullmatch(value):
        raise ValueError("Expected plain decimal numbers. Check missing values, units or separators.")
    return Decimal(value)


def display(value):
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def query(question, data):
    if not isinstance(data, str) or len(data) > LIMIT or "\x00" in data:
        raise ValueError("Use a UTF-8 CSV up to 400,000 characters.")
    try:
        reader = csv.reader(StringIO(data.lstrip("\ufeff"), newline=""), strict=True)
        headers = [v.strip() for v in next(reader, [])]
        names = [v.casefold() for v in headers]
        if (not headers or len(headers)>64 or len(set(names))!=len(names) or
                any(not name or len(name)>80 for name in names)):
            raise ValueError("Use 1–64 distinct, nonempty column names.")
        rows = []
        for row in reader:
            if not row:
                continue
            if len(row) != len(headers):
                raise ValueError(f"Unexpected field count at line {reader.line_num}.")
            if len(rows) >= 10000:
                raise ValueError("Limit the file to 10,000 data rows.")
            rows.append([cell.strip() for cell in row])
    except csv.Error:
        raise ValueError("Invalid CSV quoting or field length.") from None

    def column(label):
        key = label.strip().casefold()
        if key not in names:
            raise ValueError("Unknown column. Available columns: " + ", ".join(headers))
        return names.index(key)

    text = re.sub(r"^(?:what is |show |calculate )?(?:the )?", "", question.strip().rstrip("?"), flags=re.I)
    if text.casefold() in ("columns","list columns"):
        return ", ".join(headers), f"{len(rows)} rows · {len(headers)} columns"
    head, *filters = re.split(r"\s+where\s+", text, flags=re.I)
    if len(filters)>1:
        raise ValueError("Use a single where condition.")
    if filters:
        cond = re.fullmatch(r"(.+?)\s*(>=|<=|!=|=|>|<)\s*(.+)",filters[0])
        if not cond or cond[3][0] in "=<>":
            raise ValueError("Use where Column = value or a numeric comparison.")
        idx, sign, value = column(cond[1]), cond[2], cond[3].strip()
        if sign in COMPARE:
            cutoff = numeric(value)
            rows2 = [r for r in rows if COMPARE[sign](numeric(r[idx]),cutoff)]
        else:
            rows2 = [r for r in rows if (r[idx].casefold()==value.casefold()) == (sign=="=")]
    else:
        rows2 = rows
    parts = re.split(r"\s+(?:group\s+)?by\s+", head, maxsplit=1, flags=re.I)
    group = column(parts[1]) if len(parts)==2 else None
    match = re.fullmatch(r"(how many|count|sum|total|mean|avg|average|median|highest|lowest|min|max|minimum|maximum)(?:\s+(?:of\s+)?(.+))?",parts[0],re.I)
    if not match:
        raise ValueError("Try sum amount by city where year = 2026, count rows, or list columns.")
    op = ALIASES.get(match[1].lower(),match[1].lower())
    target = match[2] or ""
    idx = None if op=="count" and target.casefold() in ("","rows") else column(target)
    groups = defaultdict(list)
    for row in rows2:
        key = row[group] if group is not None else ""
        if group is not None and not key:
            raise ValueError("Group column contains a blank cell.")
        groups[key].append(row[idx] if idx is not None else "1")
    if len(groups)>100:
        raise ValueError("More than 100 groups. Filter the input first.")
    if not groups:
        if op!="count" or group is not None:
            raise ValueError("No matching data rows.")
        groups[""] = []
    answers = []
    rounded = False
    with localcontext() as ctx:
        ctx.prec = 60
        for key, values in sorted(groups.items()):
            if op=="count":
                value = sum(bool(v) for v in values)
            else:
                numbers = list(map(numeric, values))
                if op=="mean":
                    total = sum(numbers)
                    value = (total / len(numbers)).quantize(Decimal("0.000001"))
                    rounded |= total != value * len(numbers)
                else:
                    value = {"sum":sum, "min":min, "max":max, "median":median}[op](numbers)
            answers.append((key+" · " if group is not None else "")+display(value))
    detail = f"{op} · {len(rows2)} of {len(rows)} rows matched"
    if op=="count" and idx is not None:
        detail += " · nonempty values only"
    if rounded:
        detail += " · means rounded to 6 decimal places"
    return "\n".join(answers), detail
