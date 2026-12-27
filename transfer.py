"""Offline routing diagnostic using training-only weighted character features."""
from collections import Counter
import json
from math import log, sqrt
from pathlib import Path
import re

from aie import load_cases
from router import without_format

STOP = set("a an and as at be by for from in into is it of on or that the to with".split())


def features(text):
    words = [w for w in re.findall(r"[^\W\d_]+|\d+", text.casefold()) if w not in STOP]
    terms = set()
    for word in words:
        if word.isdecimal():
            continue
        terms.add("word:" + word)
        padded = "^" + word + "$"
        if len(word) >= 4:
            terms.update(padded[i:i+3] for i in range(len(padded)-2))
    count = sum(w.isdecimal() for w in words)
    if count:
        terms.add("numbers:" + str(min(count,3)))
    if "%" in text:
        terms.add("percentage")
    return terms


class Index:
    def __init__(self, rows):
        self.labels = {r["id"]:r["category"] for r in rows}
        vectors = {r["id"]:features(without_format(r["prompt"])) for r in rows}
        counts = Counter(term for vec in vectors.values() for term in vec)
        self.weight = {term:(1+log((1+len(rows))/(1+n)))**2 for term,n in counts.items()}
        self.unknown = (1+log(1+len(rows)))**2
        self.vectors = {key:(vec,self.norm(vec)) for key,vec in vectors.items()}

    def norm(self, vec):
        return sqrt(sum(self.weight.get(t,self.unknown) for t in sorted(vec))) or 1

    def predict(self, question):
        query = features(without_format(question))
        norm = self.norm(query)
        ranked = []
        for key, (vec,length) in self.vectors.items():
            score = sum(self.weight[t] for t in sorted(query & vec))/(norm*length)
            if score >= 0.08:
                ranked.append((-score,key))
        top = sorted(ranked)[:5]
        votes = Counter(self.labels[key] for _,key in top)
        if not votes:
            return None
        category, count = votes.most_common(1)[0]
        if count >= 3 and self.labels[top[0][1]] == category:
            return category
        return None


def diagnostic():
    cases = load_cases()
    variants = json.loads(Path(__file__).with_name("paraphrases.json").read_text(encoding="utf8"))
    controls = json.loads(Path(__file__).with_name("domain_controls.json").read_text(encoding="utf8"))
    full = Index(cases)
    predictions = []
    for case in cases:
        key = case["id"]
        fold = Index([row for row in cases if row["id"] != key])
        label = fold.predict(variants[key])
        predictions.append((key, label, case["category"]))
    return dict(rewrites=len(predictions),correct=[k for k,p,t in predictions if p==t],
                incorrect=[k for k,p,t in predictions if p and p!=t],
                abstained=sum(not p for _,p,_ in predictions), controls=len(controls),
                false_accepts=[i for i,text in enumerate(controls,1) if full.predict(text)])


if __name__ == "__main__":
    print(json.dumps(diagnostic(), indent=2))
