from concurrent.futures import ThreadPoolExecutor
import json
import tempfile
from threading import Barrier, Event
from unittest import TestCase

import httpx

from engine import solve
from gateway import Session, Halt
from ledger import usage


class SharedBudgets(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = temp.name
        self.prompts = []

    def make(self, limit, callback=None):
        def respond(request):
            text = json.loads(request.content)["messages"][0]["content"]
            self.prompts.append(text)
            if callback:
                callback()
            answer = '["outline","example"]' if text.startswith("List 2") else "done"
            return httpx.Response(200, json=dict(model="test/demo:free",provider="local",
                choices=[dict(message=dict(content=answer))],usage=dict(cost=0,total_tokens=4)))

        client = httpx.Client(transport=httpx.MockTransport(respond))
        self.addCleanup(client.close)
        return Session(client,"fixture","test/demo:free",self.temp,limit=limit,interval=0)

    def test_simultaneous_plans(self):
        session = self.make(5)
        barrier = Barrier(4)
        def ask(n):
            barrier.wait(timeout=5)
            return solve(f"subject_{n}",session=session,mode="plan",max_calls=2)
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(ask,range(4)))
        self.assertEqual(sorted(r["calls"] for r in results),[0,1,2,2])
        self.assertEqual(usage(session.path)["closed"],5)
        self.assertEqual(usage(session.path)["known_tokens"],20)
        self.assertEqual(session.remaining,0)
        for i in (0,2):
            label = self.prompts[i].split("Request: ")[1]
            self.assertIn(label,self.prompts[i+1])

    def test_zero_budget_skips_busy_session(self):
        waiting, done = Event(), Event()
        def block():
            waiting.set()
            if not done.wait(timeout=5):
                raise RuntimeError("Timed out")
        s = self.make(1,block)
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(solve,"example",session=s)
            self.assertTrue(waiting.wait(timeout=3))
            try:
                answer = pool.submit(solve,"2+3",session=s,max_calls=0).result(timeout=2)
                self.assertEqual(answer["answer"],"5")
            finally:
                done.set()
            self.assertEqual(first.result()["calls"],1)

    def test_stop_releases_scope_without_retries(self):
        def fail():
            raise httpx.ReadTimeout("fixture")
        s = self.make(3,fail)
        with self.assertRaises(Halt):
            solve("example",session=s)
        with ThreadPoolExecutor(max_workers=1) as pool:
            answer = pool.submit(solve,"other",session=s).result(timeout=2)
        self.assertEqual(answer["calls"],0)
        self.assertEqual(len(self.prompts),1)
        self.assertTrue(usage(s.path)["needs_attention"])
