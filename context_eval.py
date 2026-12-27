"""Check selected conversation indices. No stored conversations or provider calls."""
import json
from random import Random

from conversation import MAX_CONTEXT, select_context


TOPICS = [
    ("project venue", "North Hall", "East Wing"),
    ("launch day", "Monday", "Saturday"),
    ("preferred language", "English", "Kannada"),
    ("hotel budget", "3000", "2500"),
    ("editor choice", "Vim", "Emacs"),
    ("travel destination", "Pune", "Mysuru"),
    ("ticket status", "open", "closed"),
    ("book title", "Red Moon", "Blue Sky"),
]
FILL = [
    ("How does rain form?", "Water vapor cools."),
    ("Give a citrus fruit.", "Orange."),
    ("Name a fast animal.", "Cheetah."),
    ("Which planet is red?", "Mars."),
    ("What is a haiku?", "A short poem."),
    ("Define torque.", "A turning effect."),
    ("Suggest a vegetable.", "Carrot."),
    ("Name a tree.", "Cedar."),
]


def cases():
    rng = Random(27)
    for index, (key, old, new) in enumerate(TOPICS):
        other, _, value = TOPICS[(index+1)%len(TOPICS)]
        base = [dict(question=q, answer=a) for q,a in rng.sample(FILL,8)]
        i, j = sorted(rng.sample(range(6),2))
        saved = dict(question=f"{key}: {old}",answer="Understood.")
        updated = dict(question=f"{key}: {new}",answer="Updated.")
        first = base.copy()
        first[i] = saved
        yield "older",f"What is my {key}?", first, {i}, set()
        second = first.copy()
        second[j] = updated
        yield "changed",f"What is my current {key}?",second,{j},{i}
        both = first.copy()
        both[j] = dict(question=f"{other}: {value}",answer="Noted.")
        yield "combine",f"List my {key} and {other}.",both,{i,j},set()
        yield "follow_up","Explain that in detail.",base,{7},set()
        recent = first.copy()
        recent[-1] = updated
        yield "history",f"What was my previous {key} before the change?",recent,{i,7},set()


def evaluate(selector=select_context):
    report = {}
    for group, query, history, required, obsolete in cases():
        stats = report.setdefault(group,dict(total=0,covered=0,stale=0,both_conditions_met=0,chars=0))
        _, selected = selector(query,history)
        body = json.dumps([history[i] for i in selected],ensure_ascii=False)
        if len(body)>MAX_CONTEXT or len(selected)>4 or sorted(set(selected))!=selected:
            raise ValueError("Context budget or ordering violation")
        covered = required.issubset(selected)
        stale = bool(obsolete.intersection(selected))
        stats["total"] += 1
        stats["covered"] += covered
        stats["stale"] += stale
        stats["both_conditions_met"] += covered and not stale
        stats["chars"] += len(body)
    return report


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
