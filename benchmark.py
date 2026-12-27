"""Opt-in same-route evaluation. Atomic progress, no automatic retries."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from time import perf_counter
from aie import grade, load_cases
from paired import plan, summarize
from workflow import run
from scorecard import development_cases


def save(path, data):
    temp = path.with_suffix(".tmp")
    with temp.open("w", encoding="utf8") as out:
        json.dump(data, out, indent=2, allow_nan=False)
        out.flush()
        os.fsync(out.fileno())
    os.replace(temp, path)


def benchmark(session, split):
    if session.output_tokens != 128:
        raise ValueError("Benchmark output limit must be 128 tokens")
    if split == "heldout":
        data = Path(__file__).with_name("heldout_v1.json").read_bytes()
        if hashlib.sha256(data).hexdigest() != "ff04f97d28207da207822524de0ff0368534e24761cd1540abdd388f40173fc1":
            raise ValueError("Changed frozen dataset")
        cases = json.loads(data)
    elif split in ("pilot", "development"):
        cases = development_cases(split)
    elif split == "smoke":
        cases = load_cases()[:1]
    else:
        raise ValueError("Unsupported split")
    tasks = plan(cases)
    index = {c["id"]: c for c in cases}
    path = session.path.with_suffix(".json")
    mode = "synthetic" if session.synthetic else "observed"
    manifest = dict(mode=mode, split=split, seed=tasks["seed"], cases_sha256=tasks["cases_sha256"],
                    started=datetime.now(timezone.utc).isoformat(), model=session.model,
                    requested_provider=session.provider, rows=[], halt="incomplete",
                    temperature=0, max_tokens=128, planned=len(tasks["jobs"]))
    save(path, manifest)
    for job in tasks["jobs"]:
        case = index[job["id"]]
        tokens = []
        def generate(prompt):
            reply = session.ask(prompt)
            tokens.append(reply.tokens)
            return reply.answer
        start = perf_counter()
        answer, calls = run(case["prompt"], job["arm"], generate)
        elapsed = perf_counter() - start
        passed = grade(case["category"], case["expected"], answer)
        model, provider = session.route
        manifest.update(model=model, provider=provider)
        manifest["rows"].append(dict(job, calls=calls, tokens=sum(tokens), seconds=elapsed,
                                     result="correct" if passed else "wrong",
                                     cost="0", model=model, provider=provider))
        save(path, manifest)
    manifest["summary"] = summarize(cases, manifest["rows"])
    manifest["halt"] = None
    save(path, manifest)
    return path
