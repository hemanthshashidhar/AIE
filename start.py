"""Start AIE locally. No API use without --live."""
import argparse
from contextlib import ExitStack
from getpass import getpass, GetPassWarning
import warnings
import json
import os
from pathlib import Path
import secrets
import sys
from typing import Literal
import threading
import webbrowser

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, StrictBool
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

from engine import solve
from limits import SIZES, preview
from feedback import Feedback
from knowledge import Memory
from scorecard import scorecard
from router import compare as compare_routes
from gateway import Session, Halt, discover
from ledger import usage


class Turn(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    answer: str = Field(min_length=1, max_length=4000)


class Question(BaseModel):
    turns: list[Turn] = Field(default_factory=list, max_length=8)
    question: str = Field(min_length=1, max_length=4000)
    document: str | None = Field(default=None, min_length=1, max_length=40000)
    table: str | None = Field(default=None, max_length=400000)
    notes: str = Field(default="", max_length=40000)
    task_hints: StrictBool = True
    compare: StrictBool = False
    share: StrictBool = False
    web: StrictBool = False
    recall: StrictBool = False
    review: StrictBool = False
    mode: Literal["adaptive","direct","plan","math"] = "adaptive"
    max_calls: int = Field(default=4, ge=0, le=4, strict=True)
    profile: str = "default"


class Rating(BaseModel):
    action: Literal["helpful","unhelpful","stats","clear"]
    ticket: str | None = Field(default=None, max_length=32)


class Fact(BaseModel):
    profile: str = "default"
    name: str = ""
    value: str | None = None


def app_for(session=None, memory_path="private/notes.sqlite"):
    memory = Memory(memory_path)
    ratings = Feedback(Path(memory_path).with_name("feedback.sqlite"))
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "testserver"])
    token = secrets.token_urlsafe(24)
    template = Path(__file__).with_name("dashboard.html").read_text(encoding="utf8")

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, exc):
        # Avoid reflecting private document text or prompts in validation errors.
        return JSONResponse({"detail":"Invalid input type, length or option."}, status_code=422)

    @app.get("/")
    def home():
        return HTMLResponse(template.replace("SESSION_TOKEN", token).replace(
            "SESSION_MODE", "Free model" if session else "Offline"),
            headers={"Cache-Control":"no-store", "Content-Security-Policy":
                     "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"})

    @app.post("/memory")
    def memory_action(item: Fact, request: Request):
        if request.headers.get("x-aie") != token:
            raise HTTPException(403, "Open the local AIE dashboard.")
        try:
            return memory.edit(item.profile,item.name,item.value)
        except ValueError:
            raise HTTPException(400, "Use a valid profile, key and value. Limit 50 per profile.") from None

    @app.post("/ask")
    def ask(q: Question, request: Request):
        if request.headers.get("x-aie") != token:
            raise HTTPException(403, "Open the local AIE dashboard.")
        try:
            if q.document is not None:
                if q.table is not None or q.notes.strip() or not q.document.strip() or "\0" in q.document:
                    raise HTTPException(400, "Choose one nonempty plain text document without other sources.")
                result = solve(q.question, notes=q.document, max_calls=0)
                result["trace"].insert(0, "Private document")
                result["ticket"] = ratings.offer(result)
                return result
            result = solve(q.question, q.notes, session, q.compare, q.share,
                         table=q.table, facts=memory.edit(q.profile) if q.recall and q.table is None else None,
                         web=q.web, review=q.review, task_hints=q.task_hints, mode=q.mode, max_calls=q.max_calls,
                         turns=[{"question":t.question, "answer":t.answer} for t in q.turns])
            result["ticket"] = ratings.offer(result)
            return result
        except Halt as e:
            raise HTTPException(409, str(e)) from None
        except ValueError:
            raise HTTPException(400, "Check input or response format.") from None

    @app.post("/feedback")
    def feedback(item: Rating, request: Request):
        if request.headers.get("x-aie") != token:
            raise HTTPException(403, "Open the local AIE dashboard.")
        try:
            return ratings.update(item.action, item.ticket)
        except ValueError:
            raise HTTPException(400, "Expired result. Run the question again.") from None

    @app.post("/scorecard")
    def report_run(manifest: dict, request: Request):
        if request.headers.get("x-aie") != token:
            raise HTTPException(403, "Open the local AIE dashboard.")
        try:
            return scorecard(manifest)
        except (ValueError, KeyError, TypeError, ArithmeticError, OverflowError):
            raise HTTPException(400, "Select a complete, matching pilot or development JSON run.") from None

    @app.post("/tool-report")
    def report_tools(payload: dict, request: Request):
        if request.headers.get("x-aie") != token:
            raise HTTPException(403, "Open the local AIE dashboard.")
        from tool_trial import paired_report
        try:
            journal = payload["journal"]
            if not isinstance(journal, str) or len(journal) > 200000:
                raise ValueError("Invalid journal")
            return paired_report(payload["manifest"], journal.encode("utf8"))
        except (ValueError, KeyError, TypeError, ArithmeticError, RecursionError):
            raise HTTPException(400, "Expected matching completed E02 files.") from None

    @app.post("/hint-report")
    def report_hints(payload: dict, request: Request):
        if request.headers.get("x-aie") != token:
            raise HTTPException(403, "Open the local AIE dashboard.")
        from hint_trial import report_files
        try:
            data, log = payload["manifest"], payload["journal"]
            if (not isinstance(data, str) or len(data) > 200000
                    or not isinstance(log, str) or len(log) > 400000):
                raise ValueError("Invalid E03 files")
            return report_files(data.encode("utf8"), log.encode("utf8"))
        except (ValueError, KeyError, TypeError, ArithmeticError, RecursionError):
            raise HTTPException(400, "Expected matching completed E03 files.") from None

    @app.post("/routing")
    def routing(payload: dict, request: Request):
        if request.headers.get("x-aie") != token:
            raise HTTPException(403, "Open the local AIE dashboard.")
        try:
            return compare_routes(payload["runs"], payload.get("question", ""),
                                  payload.get("max_calls", 2))
        except (ValueError, KeyError, TypeError, ArithmeticError):
            raise HTTPException(400, "Choose matching development runs for distinct models.") from None

    return app


class OneShot:
    """Defer credentials and transport until a single CLI question needs a model."""

    def __init__(self, connect):
        self.connect = connect
        self.session = None

    @property
    def remaining(self):
        return self.session.remaining if self.session is not None else 12

    def ask_role(self, prompt, role):
        if self.session is None:
            self.session = self.connect()
        return self.session.ask_role(prompt, role)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    action = parser.add_mutually_exclusive_group()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--model")
    parser.add_argument("--provider")
    parser.add_argument("--reviewer", help="Optional second :free model for critiques and alternatives")
    parser.add_argument("--mode", choices=["adaptive","direct","plan","math"],default="adaptive")
    action.add_argument("--ask")
    parser.add_argument("--max-calls", type=int, choices=range(5), default=None, help="LLM calls per interactive question")
    parser.add_argument("--review", action="store_true")
    parser.add_argument("--wiki", action="store_true", help="Send question to English Wikipedia")
    parser.add_argument("--no-task-hints", action="store_true", help="Disable task-specific writing guidance for --ask")
    parser.add_argument("--compare", action="store_true")
    action.add_argument("--audit")
    parser.add_argument("--no-browser", action="store_true")
    action.add_argument("--report", type=Path, help="Recompute local pilot or development results")
    action.add_argument("--benchmark", choices=SIZES)
    parser.add_argument("--request-cap", type=int, help="Refuse a benchmark above this attempt ceiling")
    parser.add_argument("--output-tokens", type=int, help="Interactive output ceiling per call, 32 to 1024")
    args = parser.parse_args()
    if args.output_tokens is not None and (args.benchmark or not args.live
            or not 32 <= args.output_tokens <= 1024):
        parser.error("--output-tokens applies only to live interactive use and must be 32 to 1024")
    if args.no_task_hints and not args.ask:
        parser.error("--no-task-hints requires --ask")
    if args.ask is not None and not args.ask.strip():
        parser.error("Provide a nonempty question")
    if args.request_cap is not None and not args.benchmark:
        parser.error("--request-cap applies to benchmarks only")
    if args.benchmark:
        try:
            plan = preview(args.benchmark, args.request_cap)
        except ValueError as error:
            parser.error(str(error))
        if not plan["fits_cap"]:
            parser.error("Benchmark exceeds your request cap. No requests sent.")
        if args.wiki or args.review or args.compare:
            parser.error("Interactive switches cannot modify a benchmark")
    if args.live and (args.report is not None or args.audit is not None):
        parser.error("Audit and report are offline actions")
    if args.provider is not None and not args.provider.strip():
        parser.error("Supply a nonempty provider")
    if args.model is not None and not args.model.strip():
        parser.error("Supply a nonempty model")
    if args.reviewer and (not args.live or args.benchmark):
        parser.error("--reviewer applies only to live interactive questions")
    if args.max_calls is not None and (not args.ask or args.benchmark):
        parser.error("--max-calls applies only to --ask. Use the dashboard selector for interactive requests.")
    if args.report:
        try:
            print(json.dumps(scorecard(json.loads(args.report.read_text(encoding="utf8"))), indent=2))
        except (ValueError, KeyError, TypeError, ArithmeticError, OSError):
            parser.error("Provide a complete pilot or development JSON file.")
        return
    if args.audit:
        try:
            report = usage(args.audit)
        except (OSError, ValueError, TypeError, ArithmeticError, RecursionError):
            parser.error("Unreadable or inconsistent attempt journal. Check usage before retrying.")
        print(json.dumps(report, indent=2))
        raise SystemExit(int(report["needs_attention"]))
    if args.benchmark and not args.live:
        parser.error("Benchmark requires explicit --live")
    with ExitStack() as stack:
        def connect():
            if args.benchmark and plan["pinned_route_required"] and not (args.model and args.provider):
                parser.error("Specify both --model and --provider for a pinned benchmark.")
            client = stack.enter_context(httpx.Client(trust_env=False))
            model = args.model or discover(client)[0]
            print("Remote model:", model, "| Free variants only. No automatic retries.", file=sys.stderr)
            key = os.getenv("OPENROUTER_API_KEY")
            if not key:
                with warnings.catch_warnings():
                    warnings.simplefilter("error", GetPassWarning)
                    try:
                        key = getpass("Local OpenRouter key (hidden): ")
                    except (GetPassWarning, EOFError):
                        parser.error("Hidden input unavailable. Configure credentials securely on the local machine.")
            limit = plan["maximum_attempts"] if args.benchmark else 12
            session = Session(client, key, model, "runs", limit, args.provider, reviewer=args.reviewer,
                              output_tokens=args.output_tokens or 128)
            print("Attempt log:", session.path, file=sys.stderr)
            return session

        session = None
        if args.live and args.max_calls != 0:
            session = OneShot(connect) if args.ask else connect()
        if args.benchmark == "hints":
            from hint_trial import read_report, run_hints
            path = run_hints(session)
            print("Saved", path)
            print(json.dumps(read_report(path), indent=2))
            return
        if args.benchmark == "tools":
            from tool_trial import run_trial, summarize_trial
            path = run_trial(session)
            print("Saved", path)
            print(json.dumps(summarize_trial(path), indent=2))
            return
        if args.benchmark:
            from benchmark import benchmark
            path = benchmark(session, args.benchmark)
            print("Saved", path)
            report = json.loads(path.read_text(encoding="utf8"))
            for arm, stats in report["summary"]["overall"].items():
                print(arm, stats["counts"], "USD", stats["cost"])
            if args.benchmark == "pilot":
                print("Six development cases only. Open the JSON file in the scorecard.")
            if args.benchmark == "smoke":
                print("One-case connectivity check only. No quality claim.")
        elif args.ask:
            print(json.dumps(solve(args.ask, session=session, compare=args.compare, web=args.wiki, review=args.review,
                                   task_hints=not args.no_task_hints, mode=args.mode, max_calls=4 if args.max_calls is None else args.max_calls), indent=2))
        else:
            url = "http://127.0.0.1:8765"
            print(url, flush=True)
            if not args.no_browser:
                threading.Timer(1.0, webbrowser.open, args=(url,)).start()
            uvicorn.run(app_for(session), host="127.0.0.1", port=8765, access_log=False)


if __name__ == "__main__":
    try:
        main()
    except (Halt, httpx.HTTPError, ValueError, OSError) as exc:
        sys.exit(str(exc) if isinstance(exc, Halt) else "Check input, network, free model access or local files.")
