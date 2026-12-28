"""Explicitly opt-in free-model transport with a per-process attempt journal."""
import json
import os
from pathlib import Path
import re
import threading
import time
from datetime import datetime, timezone
from uuid import uuid4

import httpx
from aie import decode_reply, BilledFailure, MAX_OUTPUT, parse_cost, recorded_tokens, response_data


class Halt(RuntimeError):
    pass


def append(path, row):
    data = (json.dumps(row, allow_nan=False) + "\n").encode()
    with os.fdopen(os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600), "ab") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())


def audit(path):
    """Compatibility view of journal status."""
    from ledger import usage
    report = usage(path)
    return {key:report[key] for key in ("closed", "unresolved", "failed", "unknown_cost")}


def discover(client):
    response = client.get("https://openrouter.ai/api/v1/models", timeout=15)
    response.raise_for_status()
    choices = []
    for record in response.json()["data"]:
        name = record["id"]
        if not name.endswith(":free") or not re.fullmatch(r"[\w.-]+/[\w.-]+:free", name):
            continue
        if "text" not in record.get("architecture", {}).get("output_modalities", ["text"]):
            continue
        choices.append(name)
    if not choices:
        raise Halt("No free text model found.")
    return sorted(choices, key=lambda name: ("instruct" not in name.lower(), name))


class Session:
    def __init__(self, client, key, model, directory, limit=12, provider=None, interval=3.2, reviewer=None, output_tokens=MAX_OUTPUT):
        if not re.fullmatch(r"[\w.-]+/[\w.-]+:free", model) or not key.strip():
            raise ValueError("A free model and local key are required")
        if type(limit) is not int or not 1 <= limit <= 540:
            raise ValueError("Invalid call ceiling")
        if reviewer is not None and (not re.fullmatch(r"[\w.-]+/[\w.-]+:free", reviewer) or reviewer==model):
            raise ValueError("Choose a distinct free reviewer")
        if type(output_tokens) is not int or not 32 <= output_tokens <= 1024:
            raise ValueError("Choose an output token limit from 32 to 1024")
        self.output_tokens = output_tokens
        self.reviewer, self.review_route = reviewer, None
        self.client, self.key, self.model = client, key, model
        self.synthetic = isinstance(client._transport, httpx.MockTransport)
        self.provider, self.route, self.limit = provider, None, limit
        self.count, self.stopped = 0, False
        self.interval, self.last = interval, float("-inf")
        directory = Path(directory)
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = directory / (uuid4().hex + ".jsonl")
        self.lock = threading.RLock()

    def request_scope(self):
        """Keep all model calls for one interactive answer together."""
        return self.lock

    @property
    def remaining(self):
        with self.lock:
            return 0 if self.stopped else max(0, self.limit - self.count)

    def ask(self, prompt):
        return self.ask_role(prompt, "writer")

    def ask_role(self, prompt, role):
        use_reviewer = self.reviewer is not None and role in ("critic", "alternative")
        model = self.reviewer if use_reviewer else self.model
        with self.lock:
            if self.stopped or self.count >= self.limit:
                raise Halt("Session stopped or request limit reached.")
            if not prompt.strip() or len(prompt) > 16000:
                raise Halt("Prompt outside allowed size.")
            routing = {"allow_fallbacks": False,
                       "max_price": {"prompt": 0, "completion": 0, "request": 0}}
            if self.provider:
                routing["only"] = [self.provider]
            payload = {"model": model, "provider": routing, "temperature": 0,
                       "max_tokens": self.output_tokens, "messages": [{"role": "user", "content": prompt}]}
            time.sleep(max(0, self.last + self.interval - time.monotonic()))
            self.count += 1
            self.stopped = True
            i = self.count
            append(self.path, dict(attempt=i, state="started", utc=datetime.now(timezone.utc).isoformat()))
            self.last = time.monotonic()
            recorded = {"attempt": i, "state": "failed", "cost": None}
            try:
                r = self.client.post("https://openrouter.ai/api/v1/chat/completions",
                    headers={"Authorization": "Bearer " + self.key}, json=payload,
                    timeout=30, follow_redirects=False)
                try:
                    data = response_data(r)
                except (ValueError, RecursionError):
                    if r.status_code == 200:
                        raise
                    data = {}
                count = recorded_tokens(data)
                if count is not None:
                    recorded["tokens"] = count
                if r.status_code != 200:
                    if isinstance(data.get("usage"),dict) and "cost" in data["usage"]:
                        recorded["cost"] = str(parse_cost(data["usage"]["cost"]))
                    raise Halt(f"HTTP {r.status_code}. Check provider usage and quota before retrying.")
                reply = decode_reply(data, time.monotonic()-self.last)
                recorded.update(cost=str(reply.cost), tokens=reply.tokens, truncated=reply.truncated)
                if reply.cost != 0:
                    raise Halt("Unexpected charge. Review provider usage before continuing.")
                route = (reply.model, reply.provider)
                pinned = self.review_route if use_reviewer else self.route
                if reply.model not in (model, model.removesuffix(":free")) or (pinned and pinned != route):
                    raise Halt("Model or provider changed. No further requests.")
                if use_reviewer:
                    self.review_route = route
                else:
                    self.route = route
                recorded["state"] = "ok"
            except BilledFailure as error:
                recorded["cost"] = str(error.cost)
                raise Halt("Invalid response. Session stopped.") from None
            except Halt:
                raise
            except Exception:
                raise Halt("Connection, response or usage error. Review usage before retrying.") from None
            finally:
                append(self.path, recorded)
            self.stopped = False
            return reply
