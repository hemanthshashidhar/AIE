import tempfile
import unittest
from pathlib import Path
from feedback import Feedback


class Ratings(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"store.sqlite"
        self.f=Feedback(self.path)
        self.result=dict(route="Model", calls=1, tokens=20, answer="PRIVATE ANSWER", question="PRIVATE QUESTION")

    def test_default_no_write(self):
        self.f.offer(self.result)
        self.assertEqual(self.f.update("stats"),[])
        self.assertFalse(self.path.exists())

    def test_update_and_restart(self):
        ticket=self.f.offer(self.result)
        self.f.update("unhelpful",ticket)
        self.f.update("helpful",ticket)
        report=Feedback(self.path).update("stats")
        self.assertEqual(report,[dict(route="Model",total=1,helpful=1,calls=1,tokens=20)])
        self.assertNotIn(b"PRIVATE",self.path.read_bytes())

    def test_clear(self):
        ticket=self.f.offer(self.result)
        self.f.update("helpful",ticket)
        self.assertEqual(self.f.update("clear"),[])
        with self.assertRaises(ValueError):
            self.f.update("helpful",ticket)

    def test_bounded(self):
        old=self.f.offer(self.result)
        for _ in range(128):
            self.f.offer(self.result)
        with self.assertRaises(ValueError):
            self.f.update("helpful",old)

    def test_api(self):
        import re
        from start import app_for
        from fastapi.testclient import TestClient
        with TestClient(app_for(memory_path=self.path)) as c:
            self.assertEqual(c.post("/feedback",json={"action":"stats"}).status_code,403)
            c.headers.update({"x-aie":re.search('"X-AIE":"([^"]+)"',c.get("/").text)[1]})
            ticket=c.post("/ask",json={"question":"3*3"}).json()["ticket"]
            self.assertEqual(c.post("/feedback",json={"action":"helpful","ticket":"invalid"}).status_code,400)
            result=c.post("/feedback",json={"action":"helpful","ticket":ticket}).json()
            self.assertEqual(result,[dict(route="Calculator",total=1,helpful=1,calls=0,tokens=0)])
            self.assertEqual(c.post("/feedback",json={"action":"clear"}).json(),[])
