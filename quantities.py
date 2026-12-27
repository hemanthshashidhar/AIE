"""Exact local tools for unambiguous quantities, lists and clock intervals."""
from fractions import Fraction
import re
from statistics import median

from calculations import format_value

NUM = r"[+-]?(?:\d{1,18}(?:\.\d{1,12})?|\.\d{1,12})"
CLOCK = r"(?:[01]?\d|2[0-3]):[0-5]\d"

# Base units are meters, grams, seconds, liters and degrees Celsius.
UNITS = {}


def _add(dimension, names, factor, offset=0):
    for name in names.split():
        UNITS[name] = dimension, Fraction(str(factor)), Fraction(offset)


_add("length", "mm millimeter millimeters millimetre millimetres", "1/1000")
_add("length", "cm centimeter centimeters centimetre centimetres", "1/100")
_add("length", "m meter meters metre metres", 1)
_add("length", "km kilometer kilometers kilometre kilometres", 1000)
_add("length", "in inch inches", "0.0254")
_add("length", "ft feet foot", "0.3048")
_add("length", "yd yard yards", "0.9144")
_add("length", "mi mile miles", "1609.344")
_add("mass", "mg milligram milligrams", "1/1000")
_add("mass", "g gram grams", 1)
_add("mass", "kg kilogram kilograms", 1000)
_add("mass", "lb lbs pound pounds", "453.59237")
_add("time", "s sec second seconds", 1)
_add("time", "min minute minutes", 60)
_add("time", "h hr hour hours", 3600)
_add("time", "day days", 86400)
_add("volume", "ml milliliter milliliters millilitre millilitres", "1/1000")
_add("volume", "l liter liters litre litres", 1)
_add("temperature", "°c celsius", 1)
_add("temperature", "°f fahrenheit", "5/9", Fraction(-160, 9))
_add("temperature", "k kelvin", 1, Fraction("-273.15"))


def convert(number, source, target):
    if source not in UNITS or target not in UNITS:
        return None
    kind, scale, zero = UNITS[source]
    other, multiplier, shift = UNITS[target]
    base = number * scale + zero
    if kind != other or (kind == "temperature" and base < Fraction("-273.15")):
        return None
    result = (base - shift) / multiplier
    if (result * multiplier + shift - zero) / scale != number:
        return None
    return result


def _minute(text):
    hours, minutes = map(int, text.split(":"))
    return hours * 60 + minutes


def quantity(question):
    """Only match the entire request. Abstain on extra clauses or unclear units."""
    if len(question) > 600:
        return None
    original = " ".join(question.split()).removesuffix("?").removesuffix(".")
    text = original.lower()
    text = re.sub(r"^(?:what is|what's|find|calculate|compute)\s+(?:the )?", "", text)
    match = re.fullmatch(rf"(?:convert )?({NUM})\s*([a-z°]+) (?:in|to|into) ([a-z°]+)", text)
    if match:
        value, source, target = match.groups()
        # Prefix case matters, e.g. Mg and mg are different units.
        original_units = re.findall(r"[a-zA-Z°]+", original)[-3::2]
        display = {"°c":"°C", "°f":"°F", "k":"K", "ml":"mL", "l":"L"}
        if any(len(u) <= 3 and u not in (u.lower(), display.get(u.lower())) for u in original_units):
            return None
        result = convert(Fraction(value), source, target)
        if result is not None:
            return f"{format_value(result)} {display.get(target, target)}", "Unit conversion", "Converted through a common base unit and checked the reverse conversion."
        return None

    match = re.fullmatch(rf"(?:how many )?minutes (?:between|from) ({CLOCK}) (?:and|to) ({CLOCK})( (?:the )?(?:following|next) day)?", text)
    if match:
        start, stop, next_day = match.groups()
        elapsed = _minute(stop) - _minute(start) + (1440 if next_day else 0)
        if elapsed < 0:
            return None
        return str(elapsed), "Time interval", "Clock minutes assuming a fixed offset and 24-hour days."

    match = re.fullmatch(r"(mean|average|median|sum|minimum|maximum) (?:of )?(.+)", text)
    if match:
        op, numbers = match.groups()
        if re.search(r"\d,\d{3}(?!\d)", numbers):
            return None  # ambiguous thousands separator
        parts = re.split(r"\s*(?:,\s*(?:and\s+)?|\s+and\s+)", numbers)
        if not 2 <= len(parts) <= 40 or not all(re.fullmatch(NUM, p) for p in parts):
            return None
        values = [Fraction(p) for p in parts]
        ops = {"mean":lambda x:sum(x)/len(x), "average":lambda x:sum(x)/len(x),
               "sum":sum, "median":median, "minimum":min, "maximum":max}
        return format_value(ops[op](values)), "List arithmetic", f"Exact {op} of {len(values)} numbers."

    match = re.fullmatch(rf"(?:the )?({NUM})\s*% off ({NUM})", text)
    if match:
        rate, price = map(Fraction, match.groups())
        if 0 <= rate <= 100 and price >= 0:
            return format_value(price*(100-rate)/100), "Discount", "Price after discount, before rounding or taxes."
    return None
