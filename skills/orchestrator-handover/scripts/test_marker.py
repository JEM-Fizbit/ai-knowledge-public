"""python3 -m unittest, or run directly: the marker never has two holders, or none."""
import json
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPT = Path(__file__).with_name("marker.py")


class Marker(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.f = Path(self.dir.name) / "orchestrator.json"
        self.f.write_text('{"label": "old", "claimed_at": "2026-12-06T01:02:02Z"}')  # the pre-skill format

    def tearDown(self):
        self.dir.cleanup()

    def run_(self, *args):
        return subprocess.run([sys.executable, SCRIPT, self.f, *args], capture_output=True, text=True).returncode

    def holder(self):
        return json.loads(self.f.read_text())["label"]

    def to_passed(self):
        self.assertEqual(0, self.run_("offer", "--me", "old", "--next", "new"))
        self.assertEqual(0, self.run_("ready", "--me", "new", "--session", "n"))
        self.assertEqual("old", self.holder())
        self.assertEqual(0, self.run_("pass", "--me", "old", "--next", "new"))
        self.assertEqual("new", self.holder())

    def test_full_switch(self):
        self.to_passed()
        self.assertEqual(0, self.run_("confirm", "--me", "new"))
        self.assertEqual(2, self.run_("takeback", "--me", "old"))
        self.assertEqual(0, self.run_("wait", "--for", "confirmed", "--next", "new", "--minutes", "0"))

    def test_no_pass_before_ready(self):
        self.run_("offer", "--me", "old", "--next", "new")
        self.assertEqual(2, self.run_("pass", "--me", "old", "--next", "new"))
        self.assertEqual(3, self.run_("wait", "--for", "ready", "--next", "new", "--minutes", "0"))
        self.assertEqual("old", self.holder())

    def test_silent_successor_is_undone_and_stands_down(self):
        self.to_passed()
        self.assertEqual(0, self.run_("takeback", "--me", "old"))
        self.assertEqual("old", self.holder())
        self.assertEqual(2, self.run_("confirm", "--me", "new"))

    def test_strangers_cannot_take_it(self):
        self.assertEqual(2, self.run_("claim", "--me", "x", "--session", "x"))
        self.assertEqual(2, self.run_("ready", "--me", "x", "--session", "x"))
        self.assertEqual(2, self.run_("takeback", "--me", "x"))
        self.assertEqual(0, self.run_("claim", "--me", "x", "--session", "x", "--replace", "old"))

    def test_confirm_and_takeback_race_has_one_winner(self):
        for _ in range(10):
            self.f.write_text('{"label": "old"}')
            self.to_passed()
            with ThreadPoolExecutor(2) as pool:
                codes = list(pool.map(lambda c: self.run_(*c), [("confirm", "--me", "new"), ("takeback", "--me", "old")]))
            self.assertEqual([0, 2], sorted(codes))
            self.assertEqual("new" if codes[0] == 0 else "old", self.holder())


if __name__ == "__main__":
    unittest.main()
