"""Generate immutable E01 v1 evaluation data. Never import into policy code."""
import json
from math import comb, gcd

MATH = " Return only a plain decimal number without units or grouping separators."
FORMAT = " Output only the result without quotes or extra whitespace."
CONTEXT = " Copy the exact answer from the text or return UNKNOWN if absent. No extra text or whitespace."


def build():
    cases = []

    def add(group, family, question, answer):
        suffix = {"math": MATH, "format": FORMAT, "context": CONTEXT}[group]
        cases.append(dict(id=f"H{len(cases)+1:02}", category=group, family=family,
                          prompt=question + suffix, expected=str(answer)))

    for i, (x, y) in enumerate([(14, 21), (32, 20), (45, 27), (25, 49), (42, 56), (72, 54)]):
        add("math", "gcd", f"Find the greatest common divisor of {x} and {y}.", gcd(x, y))
        add("math", "pairs", f"How many distinct unordered pairs can be selected from {x} distinct cards?", comb(x, 2))
        add("math", "linear", f"Solve for t given {i+2}t + {x} = {x+(i+2)*(i-3)}.", i-3)
        add("math", "scale", f"A map has scale 1:{(i+1)*1000}. What actual distance in metres does {y} cm represent?", (i+1)*10*y)
        add("math", "walk", f"Starting at position {x}, move left {y} steps and right {i+2} steps. Each step is one unit. What is the final coordinate?", x-y+i+2)

    for word in ("pepper", "cocoa", "banana", "radar", "tattoo", "level"):
        add("format", "dedup", f"Keep only the first occurrence of each letter in '{word}', preserving order.", "".join(dict.fromkeys(word)))
        add("format", "rotation", f"Move the first two letters of '{word}' to the end in their original order.", word[2:]+word[:2])
        add("format", "mask", f"In '{word}', replace every occurrence of its first letter with *.", word.replace(word[0], "*"))
        add("format", "brackets", f"Wrap each character of '{word}' in square brackets with no separators.", "".join(f"[{c}]" for c in word))
        add("format", "alternate", f"From '{word}' take letters at positions 1, 3, 5 and so on, counting from 1. Concatenate without spaces.", word[::2])

    for i, (a, b, c) in enumerate([("Oak","Pine","Elm"), ("Kite","Gull","Wren"), ("Mars","Earth","Venus"),
                                     ("Ruby","Pearl","Opal"), ("Cedar","Ash","Birch"), ("Lime","Plum","Fig")]):
        add("context", "ordering", f"{a} finished after {b}. {c} finished after {a}. Who finished second among the three?", a)
        add("context", "exclusion", f"The only candidates are {c}, {b} and {a}. Both {a} and {c} withdrew. Which candidate remains?", b)
        add("context", "intersection", f"Group X contains {a} and {c}. Group Y contains {c} and {b}. Which member is in both?", c)
        add("context", "alias", f"The callsign for {b} is {a}. The callsign for {a} is {c}. Which entity has callsign {a}?", b)
        q = (f"{a} scored more than {b}. {c} also scored more than {b}. "
             f"Who scored more between {a} and {c}?")
        add("context", "partial_order", q, "UNKNOWN")
    return cases


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
