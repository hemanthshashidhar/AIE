"""User-initiated local ratings. Raw answers and prompts never enter the database."""
from collections import OrderedDict
from contextlib import closing
from pathlib import Path
from threading import Lock
import secrets
import sqlite3


class Feedback:
    def __init__(self, path):
        self.path = Path(path)
        self.pending = OrderedDict()
        self.lock = Lock()

    def offer(self, result):
        token = secrets.token_hex(16)
        with self.lock:
            self.pending[token] = (result["route"],result["calls"],result["tokens"])
            if len(self.pending)>128:
                self.pending.popitem(last=False)
        return token

    def update(self, action, ticket=None):
        with self.lock:
            if action not in ("helpful","unhelpful","stats","clear"):
                raise ValueError("Unknown action")
            if action in ("helpful","unhelpful") and ticket not in self.pending:
                raise ValueError("Rating expired")
            if action == "clear":
                self.pending.clear()
            if not self.path.exists():
                if action in ("stats","clear"):
                    return []
                self.path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
                self.path.touch(mode=0o600,exist_ok=True)
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute("PRAGMA secure_delete=ON")
                db.execute("""CREATE TABLE IF NOT EXISTS ratings(
                    id TEXT PRIMARY KEY, route TEXT, calls INTEGER, tokens INTEGER, helpful INTEGER)""")
                if action=="clear":
                    db.execute("DELETE FROM ratings")
                elif action in ("helpful","unhelpful"):
                    db.execute("INSERT OR REPLACE INTO ratings VALUES(?,?,?,?,?)",
                               (ticket, *self.pending[ticket], int(action=="helpful")))
                data = db.execute("""SELECT route, count(*), sum(helpful), sum(calls), sum(tokens)
                                    FROM ratings GROUP BY route ORDER BY route""")
                return [dict(route=route, total=n, helpful=h, calls=c, tokens=t) for route,n,h,c,t in data]
