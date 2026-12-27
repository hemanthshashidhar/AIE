import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from doctor import check


class Doctor(unittest.TestCase):
    def test_no_dependencies(self):
        path = Path(__file__).resolve().with_name("doctor.py")
        report = subprocess.check_output([sys.executable, "-S", str(path), "--json"],
                                         cwd=path.parent.parent, text=True)
        data = json.loads(report)
        self.assertTrue(data["ok"])
        self.assertEqual(data["model_calls"], 0)
        self.assertEqual(data["tools_deferred"], 4)
        self.assertEqual(data["routing_rewrites_supported"], 0)

    def test_changed_reference(self):
        with patch("doctor.FILES", {"dev.json": "changed"}):
            result = check()
            self.assertFalse(result["ok"])
            self.assertIn("dev.json",result["problems"][0])

    def test_no_network(self):
        with patch("socket.socket.connect", side_effect=AssertionError("Unexpected connection")):
            self.assertTrue(check()["ok"])

    def test_does_not_accept_live_flag(self):
        process = subprocess.run(["bash","run.sh","--check","--live"], capture_output=True,
                                 cwd=Path(__file__).parent)
        self.assertEqual(process.returncode,2)
