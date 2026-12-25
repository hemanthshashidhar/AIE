"""Offline development-only recommendations. No model calls or policy changes."""
import argparse
import json
import re
from pathlib import Path

from paired import ARMS
from scorecard import metrics, validate


def features(prompt):
    words = re.findall(r"[^\W\d_]+|\d+", prompt.casefold())
    words = ["#" if word.isdecimal() else word for word in words]
    return set(words) | set(zip(words, words[1:]))


def neighbors(query, train, vectors):
    ranked = []
    for i in train:
        common = len(query & vectors[i])
        similarity = common / max(1, len(query | vectors[i]))
        if common >= 3 and similarity >= .12:
            ranked.append((-similarity, i))
    return [i for _, i in sorted(ranked)[:5]]


def without_format(prompt):
    """Development sensitivity check only. Leave the benchmark itself untouched."""
    for suffix in (
        " Return only a plain decimal number without units or grouping separators.",
        " Output only the result without quotes or extra whitespace.",
        " Copy the exact answer from the text or return UNKNOWN if absent. No extra text or whitespace.",
    ):
        prompt = prompt.removesuffix(suffix)
    return prompt


def compare(runs, question="", max_calls=2):
    if not isinstance(runs, list) or not 2 <= len(runs) <= 6:
        raise ValueError("Select two to six runs.")
    if type(max_calls) is not int or max_calls not in (1, 2):
        raise ValueError("Choose a one or two call ceiling.")
    if not isinstance(question, str) or len(question) > 2000:
        raise ValueError("Invalid question.")
    tables = {}
    for run in runs:
        if (not isinstance(run, dict) or run.get("split") != "development"
                or type(run.get("temperature")) not in (int, float)
                or run["temperature"] != 0 or run.get("max_tokens") != 128
                or run.get("mode") != runs[0].get("mode")):
            raise ValueError("Require matching development runs and generation settings.")
        cases, table = validate(run)
        model = run["model"]
        if any(model.strip().casefold() == other.strip().casefold() for other in tables):
            raise ValueError("Duplicate model.")
        tables[model] = table

    vectors = {c["id"]: features(c["prompt"]) for c in cases}
    stripped = {c["id"]: features(without_format(c["prompt"])) for c in cases}
    ids = list(vectors)
    # Selective may use a second call, even if it never did in the sample.
    arms = ARMS if max_calls == 2 else ("raw", "prompt")
    options = [(model, arm) for model in sorted(tables) for arm in arms]

    def row(option, i):
        model, arm = option
        return tables[model][i, arm]

    def pick(train):
        def rank(option):
            m = metrics([row(option, i) for i in train])
            return -m["correct"], m["failed"], m["calls"], m["tokens"]
        return min(options, key=rank)

    def describe(option):
        model, arm = option
        return dict(model=model, provider=row(option, ids[0])["provider"], arm=arm)

    def choose(query, train, default):
        similar = neighbors(query, train, vectors)
        if len(similar) < 3:
            return default, []
        return pick(similar), similar

    selected, baseline, folds = [], [], []
    for i in ids:
        train = [j for j in ids if j != i]
        default = pick(train)
        choice, support = choose(vectors[i], train, default)
        selected.append(row(choice, i))
        baseline.append(row(default, i))
        folds.append(dict(id=i, choice=describe(choice), global_choice=describe(default),
                          neighbors=support,
                          supported_without_format=len(neighbors(stripped[i], train, stripped)) >= 3))

    def wins(left, right):
        return [a["id"] for a, b in zip(left, right, strict=True)
                if a["result"] == "correct" and b["result"] != "correct"]

    result = dict(mode=runs[0]["mode"], max_calls=max_calls, folds=folds,
                  routed=metrics(selected), global_choice=metrics(baseline),
                  wins=wins(selected, baseline), losses=wins(baseline, selected),
                  supported_without_format=sum(f["supported_without_format"] for f in folds),
                  fallback_count=sum(not fold["neighbors"] for fold in folds))
    if question.strip():
        choice, support = choose(features(question), ids, pick(ids))
        result["preview"] = dict(**describe(choice), neighbors=support,
                                 basis="neighbors" if support else "global")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--question", default="")
    parser.add_argument("--max-calls", type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    try:
        runs = [json.loads(path.read_text(encoding="utf8")) for path in args.files]
        print(json.dumps(compare(runs, args.question, args.max_calls), indent=2))
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, RecursionError):
        parser.error("Use 2–6 complete development manifests from distinct models with matching settings.")
