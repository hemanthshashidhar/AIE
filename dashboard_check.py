"""Optional Node handler test with a simulated DOM. Uses only loopback and a fake model."""
import json
from pathlib import Path
import subprocess
import socket
from tempfile import TemporaryDirectory
from threading import Thread
from types import SimpleNamespace
import time

import httpx
import uvicorn

from gateway import Session
from start import app_for
from tool_trial import run_trial
from hint_trial import run_hints


class Fixture:
    remaining = 100

    def __init__(self):
        self.prompts = []

    def ask(self, prompt):
        self.prompts.append(prompt)
        answer = '[["mul","n0","n1"]]' if prompt.startswith("Translate the numeric") else "simulated answer"
        if prompt == "6 / 9":
            answer = "2/3"
        if prompt == "Return a JSON object.":
            answer = "{}"
        if prompt.startswith("Choose a passage"):
            answer = json.dumps(dict(source=1,quote="open"))
        return SimpleNamespace(answer=answer, tokens=7, model="fixture", provider="local")


def main():
    fixture = Fixture()
    with TemporaryDirectory() as tmp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        origin = "http://127.0.0.1:" + str(sock.getsockname()[1])
        config = uvicorn.Config(app_for(fixture, Path(tmp)/"db.sqlite"), log_level="error")
        server = uvicorn.Server(config)
        thread = Thread(target=server.run, kwargs={"sockets":[sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(.05)
            assert server.started
            def respond(request):
                return httpx.Response(200, json=dict(model="demo/a:free", provider="fixture",
                    usage=dict(cost=0,total_tokens=3), choices=[dict(message=dict(content="0"))]))

            with httpx.Client(transport=httpx.MockTransport(respond)) as http:
                session = Session(http, "fixture", "demo/a:free", tmp, provider="fixture", interval=0)
                manifest = run_trial(session)
                hints = Session(http, "fixture", "demo/a:free", tmp, limit=21, provider="fixture", interval=0)
                hint_path = run_hints(hints)
                pair = json.dumps([manifest.read_text(), session.path.read_bytes().decode("utf8"),
                                   hint_path.read_text(), hints.path.read_bytes().decode("utf8")])
            subprocess.run(["node", str(Path(__file__).with_name("dashboard_check.cjs")), origin],
                           check=True, timeout=30, input=pair, text=True)
            assert "lighthouse" in fixture.prompts[1]
            assert all("appointment" not in p for p in fixture.prompts)
        finally:
            server.should_exit = True
            thread.join(timeout=5)


if __name__ == "__main__":
    main()
