"""Measure lexical routing coverage without predicting answer quality."""
import json
from pathlib import Path

from aie import load_cases
from router import features, neighbors, without_format


def coverage():
    cases = load_cases()
    variants = json.loads(Path(__file__).with_name("paraphrases.json").read_text(encoding="utf8"))
    prompts = {c["id"]: c["prompt"] for c in cases}
    if (variants.keys() != prompts.keys() or len(set(variants.values())) != len(cases)
            or any(not q.strip() or q in prompts.values() or without_format(q) != q
                   for q in variants.values())):
        raise ValueError("Expected one new natural question per development case.")
    kinds = {c["id"]: c["category"] for c in cases}
    vectors = {i: features(prompt) for i, prompt in prompts.items()}
    bare = {i: features(without_format(prompt)) for i, prompt in prompts.items()}

    def evaluate(queries, training):
        supported, same_category = [], []
        for i, query in queries.items():
            # Never retrieve the development original for its own rewrite.
            other = [j for j in training if j != i]
            matches = neighbors(features(query), other, training)
            if len(matches) >= 3:
                supported.append(i)
                if sum(kinds[i] == kinds[j] for j in matches) > len(matches) / 2:
                    same_category.append(i)
        return dict(total=len(queries), supported=len(supported), ids=supported,
                    majority_category_matches=len(same_category))

    return dict(original=evaluate(prompts, vectors),
                rewrite=evaluate(variants, vectors),
                rewrite_against_stripped=evaluate(variants, bare))


if __name__ == "__main__":
    print(json.dumps(coverage(), indent=2))
