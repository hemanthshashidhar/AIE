"""Start AIE locally. No API use without --live."""
import argparse
from getpass import getpass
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
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

from engine import solve
from feedback import Feedback
from knowledge import Memory
from scorecard import scorecard
from router import compare as compare_routes
from gateway import Session, Halt, audit, discover


class Turn(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    answer: str = Field(min_length=1, max_length=4000)


class Question(BaseModel):
    turns: list[Turn] = Field(default_factory=list, max_length=8)
    question: str = Field(min_length=1, max_length=4000)
    table: str | None = Field(default=None, max_length=400000)
    notes: str = Field(default="", max_length=40000)
    compare: bool = False
    share: bool = False
    web: bool = False
    recall: bool = False
    review: bool = False
    mode: Literal["adaptive","direct","plan"] = "adaptive"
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
            result = solve(q.question, q.notes, session, q.compare, q.share,
                         table=q.table, facts=memory.edit(q.profile) if q.recall and q.table is None else None,
                         web=q.web, review=q.review, mode=q.mode, max_calls=q.max_calls,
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--model")
    parser.add_argument("--provider")
    parser.add_argument("--reviewer", help="Optional second :free model for critiques and alternatives")
    parser.add_argument("--mode", choices=["adaptive","direct","plan"],default="adaptive")
    parser.add_argument("--ask")
    parser.add_argument("--max-calls", type=int, choices=range(5), default=None, help="LLM calls per interactive question")
    parser.add_argument("--review", action="store_true")
    parser.add_argument("--wiki", action="store_true", help="Send question to English Wikipedia")
    parser.add_argument("--compare", action="store_true")
    parser.add_argument("--audit")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--report", type=Path, help="Recompute local pilot or development results")
    parser.add_argument("--benchmark", choices=["smoke", "pilot", "development", "heldout", "tools"])
    args = parser.parse_args()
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
        print(audit(args.audit))
        return
    if args.benchmark and not args.live:
        parser.error("Benchmark requires explicit --live")
    with httpx.Client(trust_env=False) as client:
        session = None
        if args.live and args.max_calls != 0:
            if args.benchmark in ("development", "heldout", "tools") and not (args.model and args.provider):
                parser.error("Specify both --model and --provider for a pinned benchmark.")
            model = args.model or discover(client)[0]
            print("Remote model:", model, "| Free variants only. No automatic retries.")
            key = os.getenv("OPENROUTER_API_KEY") or getpass("Local OpenRouter key (hidden): ")
            limit = {"smoke":6, "tools":12, "pilot":36, "development":180, "heldout":540}.get(args.benchmark, 12)
            session = Session(client, key, model, "runs", limit, args.provider, reviewer=args.reviewer)
            print("Attempt log:", session.path)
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
            print(json.dumps(solve(args.ask, session=session, compare=args.compare, web=args.wiki, review=args.review, mode=args.mode, max_calls=4 if args.max_calls is None else args.max_calls), indent=2))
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
