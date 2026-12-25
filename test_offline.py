"""Exercise a clean Python install with site packages disabled."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class Offline(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run([sys.executable, "-S", "offline.py", *args], capture_output=True,
                              cwd=Path(__file__).parent, text=True, timeout=8,
                              input="Solve 3(x+4)=2x+19")

    def test_no_site_packages(self):
        result = self.invoke("--ask", "-")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["answer"], "x = 7")

    def test_local_notes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"sample.txt"
            path.write_text("Only 7 tickets remain.", encoding="utf8")
            result = self.invoke("--ask", "How many tickets?", "--notes", str(path))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("7 tickets", json.loads(result.stdout)["answer"])

    def test_cannot_enable_network(self):
        for mode in ("--wiki", "--live"):
            self.assertEqual(self.invoke("--ask", "weather", mode).returncode, 2)
