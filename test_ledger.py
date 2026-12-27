import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from gateway import append
from ledger import usage


class Ledger(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.log = Path(tmp.name) / "test.jsonl"

    def record(self, i, state="ok", cost="0", tokens=7):
        append(self.log, dict(attempt=i,state="started"))
        if state:
            append(self.log, dict(attempt=i,state=state,cost=cost,tokens=tokens))

    def test_failed_metered_and_unknown(self):
        self.record(1,"failed","0.0000012",None)
        self.record(2,"failed","0.0000031",8)
        self.record(3,"failed",None,None)
        report = usage(self.log)
        self.assertEqual(report["charged"], [1,2])
        self.assertEqual(report["unknown_cost"], [3])
        self.assertEqual(report["known_cost_usd"], "0.0000043")
        self.assertEqual(report["known_tokens"], 8)
        self.assertIsNone(report["total_tokens"])
        self.assertIsNone(report["total_cost_usd"])

    def test_pending(self):
        self.record(1)
        self.record(2,None)
        p = subprocess.run([sys.executable,"-S","ledger.py",self.log],capture_output=True,text=True)
        self.assertEqual(p.returncode,1)
        report = json.loads(p.stdout)
        self.assertEqual(report["unresolved"], [2])
        self.assertIsNone(report["total_cost_usd"])
        self.assertEqual(report["known_tokens"],7)

    def test_clean(self):
        self.record(1)
        report = usage(self.log)
        self.assertFalse(report["needs_attention"])
        self.assertEqual(report["total_cost_usd"],"0")
        self.assertEqual(report["total_tokens"],7)

    def test_reject_malformed(self):
        for line in ["", '{"attempt":1,"attempt":1,"state":"started"}\n',
                     '{"attempt":2,"state":"started"}\n', 'null\n',
                     '{"attempt":true,"state":"started"}\n', " "*8200+"\n"]:
            self.log.write_text(line)
            with self.assertRaises(ValueError):
                usage(self.log)

    def test_range_and_sign(self):
        for cost in ["-1","NaN","1E200","1E-200"]:
            self.log.write_text("")
            self.record(1, cost=cost)
            with self.assertRaises(ValueError):
                usage(self.log)
