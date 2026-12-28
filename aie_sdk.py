"""Embed AIE from a source checkout. Local tools require only Python."""
from collections import deque
from contextlib import contextmanager
from threading import Lock
from typing import Protocol

from conversation import MAX_TURNS
from engine import solve


class Completion(Protocol):
    answer: str
    tokens: int
    model: str
    provider: str


class FreeSession(Protocol):
    """Trusted adapter. Enforce free-only requests, attempt limits and route pins."""

    @property
    def remaining(self) -> int: ...

    def ask(self, prompt: str) -> Completion: ...


class Client:
    """One isolated conversation. No disk storage and no network by default."""

    def __init__(self, *, session: FreeSession | None = None, remember=False):
        if type(remember) is not bool:
            raise ValueError("Use an explicit boolean for remember")
        self._session = session
        self._remember = remember
        self._history = deque(maxlen=MAX_TURNS)
        self._lock = Lock()
        self._closed = False

    def undo(self):
        """Forget the last remembered exchange. Return its question without sending it."""
        with self._lock:
            if self._closed:
                raise RuntimeError("Client closed")
            if self._history:
                return self._history.pop()["question"]
            return None

    def clear(self):
        with self._lock:
            self._history.clear()

    def close(self):
        """Discard chat state. An externally supplied adapter belongs to its caller."""
        with self._lock:
            self._history.clear()
            self._session = None
            self._closed = True

    @property
    def turns(self):
        with self._lock:
            return len(self._history)

    def ask(self, question: str, *, notes="", table=None, max_calls=4, compare=False,
            mode="adaptive", review=False, share=False, task_hints=True):
        """Run a request. A zero call limit never contacts the adapter."""
        if not isinstance(question, str) or not isinstance(notes, str):
            raise ValueError("Question and notes must be text")
        if any(type(flag) is not bool for flag in (compare, review, share, task_hints)):
            raise ValueError("Use explicit booleans for request options")
        if table is not None and (not isinstance(table, str) or notes.strip()):
            raise ValueError("Supply a text table or notes separately")
        with self._lock:
            if self._closed:
                raise RuntimeError("Client closed")
            result = solve(question, notes, self._session if max_calls else None,
                           compare, share, table=table, max_calls=max_calls,
                           review=review, mode=mode, task_hints=task_hints, turns=list(self._history))
            if self._remember and result.get("context_eligible") and result["calls"]:
                self._history.append({"question": question, "answer": result["answer"]})
            return result


@contextmanager
def openrouter(*, api_key, model, provider, max_requests, directory="runs", remember=False, output_tokens=128):
    """Open a pinned free session for a limited number of requests."""
    import httpx
    from gateway import Session

    if not isinstance(provider, str) or not provider.strip():
        raise ValueError("Specify one provider")
    if type(max_requests) is not int or not 1 <= max_requests <= 12:
        raise ValueError("The interactive session ceiling must be between 1 and 12")
    with httpx.Client(trust_env=False) as http:
        session = Session(http, api_key, model, directory, limit=max_requests, provider=provider,
                          output_tokens=output_tokens)
        client = Client(session=session, remember=remember)
        try:
            yield client
        finally:
            client.close()
