"""Fast offline checks for a source checkout. No account or packages needed."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from aie_sdk import Client
from evidence_eval import evaluate
from tool_trial import preflight
from wording import coverage


FILES = {
    "dev.json": "7957ab1d0dc743751cb2c6478704695d8d3942e982b89449edec6b28b4d3be3d",
    "paraphrases.json": "318aa65e326923ad11b5fec8029d9b7dbdb6cbca452a9e26ac06e08ac7aecca4",
    "evidence_cases.json": "f07939e179d999635e7d11eb125cf3b706280fb82e3f5401c4b221b7398e1cf9",
}


def check():
    problems = []
    for name, digest in FILES.items():
        if hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() != digest:
            problems.append(name + " differs from reference")
    if problems:
        return dict(ok=False, problems=problems)
    client = Client()
    checks = [
        ("calculator", "0.2 + 0.1", {}, "0.3"),
        ("equation", "solve 3x + 5 = 17", {}, "x = 4"),
        ("units", "72 inches in feet", {}, "6 feet"),
        ("table", "sum score", {"table":"score\n4\n9"}, "13"),
        ("notes", "room 7", {"notes":"Room 6 red\nRoom 7 blue"}, "Line 2 · Room 7 blue"),
    ]
    for name, question, options, answer in checks:
        result = client.ask(question, **options)
        if result["answer"] != answer or result["calls"] != 0:
            problems.append(name)
    evidence, tools, transfer = evaluate(), preflight(), coverage()
    if evidence["misses"]:
        problems.append("evidence source sets")
    if tools["local_errors"] or len(tools["selected"]) != 8:
        problems.append("E02 local decisions")
    return dict(ok=not problems, problems=problems, local_checks=len(checks),
                source_sets_matched=evidence["matched"], source_sets_total=evidence["total"],
                tools_selected=len(tools["selected"]), tools_deferred=len(tools["fallback"]),
                routing_rewrites_supported=transfer["rewrite"]["supported"],
                routing_rewrites_total=transfer["rewrite"]["total"], model_calls=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        data = check()
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, RecursionError):
        data = dict(ok=False, problems=["Cannot read or validate bundled fixtures"])
    if args.json:
        print(json.dumps(data, indent=2))
    elif data["ok"]:
        print("Offline checks passed · 0 model calls")
        print("Local tools checked · {local_checks}".format(**data))
        print("Expected source sets · {source_sets_matched}/{source_sets_total}".format(**data))
        print("E02 · {tools_selected} answered locally · {tools_deferred} deferred".format(**data))
        print("Router coverage on rewrites · {routing_rewrites_supported}/{routing_rewrites_total}".format(**data))
        print("Routing stays advisory. Model quality has not been measured by this check.")
    else:
        print("Offline checks failed · " + ", ".join(data["problems"]), file=sys.stderr)
    return int(not data["ok"])


if __name__ == "__main__":
    sys.exit(main())
