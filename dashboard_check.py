"""Optional Node handler test with a simulated DOM. Uses only loopback and a fake model."""
from pathlib import Path
import subprocess
import socket
from tempfile import TemporaryDirectory
from threading import Thread
from types import SimpleNamespace
import time

import uvicorn


from start import app_for


class Fixture:
    remaining = 100

    def __init__(self):
        self.prompts = []

    def ask(self, prompt):
        self.prompts.append(prompt)
        return SimpleNamespace(answer="simulated answer", tokens=7, model="fixture", provider="local")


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
            subprocess.run(["node", str(Path(__file__).with_name("dashboard_check.cjs")), origin],
                           check=True, timeout=30)
            assert "lighthouse" in fixture.prompts[1]
            assert all("appointment" not in p for p in fixture.prompts)
        finally:
            server.should_exit = True
            thread.join(timeout=5)


if __name__ == "__main__":
    main()
