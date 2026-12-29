"""Strict local-only CLI. Works with standard Python and no third-party packages."""
import argparse
import json
from pathlib import Path
import sys

from engine import solve
from knowledge import Memory


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--ask", required=True, help="Question, or - to read from stdin")
    files = parser.add_mutually_exclusive_group()
    files.add_argument("--csv", type=Path, help="Local comma-separated file")
    files.add_argument("--notes", type=Path, help="Local UTF-8 text file, up to 40000 characters")
    parser.add_argument("--recall", metavar="PROFILE", help="Search a previously saved profile locally")
    args = parser.parse_args()
    try:
        question = sys.stdin.read(4001) if args.ask == "-" else args.ask
        notes = ""
        if args.notes:
            if not args.notes.is_file():
                parser.error("Provide a regular text file.")
            with args.notes.open(encoding="utf8") as f:
                notes = f.read(40001)
        table = None
        if args.csv:
            if not args.csv.is_file() or args.recall:
                parser.error("Use a regular CSV file without profile recall.")
            with args.csv.open(encoding="utf8", newline="") as f:
                table = f.read(400001)
        facts = Memory("private/notes.sqlite").edit(args.recall) if args.recall else None
        print(json.dumps(solve(question, notes, facts=facts, table=table), ensure_ascii=False, indent=2))
    except (OSError, ValueError):
        parser.error("Check the question, profile and local UTF-8 notes file.")


if __name__ == "__main__":
    main()
