"""Exercise the CLI against a disposable main checkout. No session or network calls."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent


class Companion(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.m = self.root / "runs" / "orchestrator.json"
        self.db = self.m.with_name("companion-audit.json")
        self.git("init", "-q")
        (self.root / ".gitignore").write_text("runs/\n")
        (self.root / "work").write_text("baseline")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.marker("claim", "--me", "Parent", "--session", "O")

    def git(self, *args):
        return subprocess.check_output(
            [
                "git",
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=test@example.invalid",
                "-c",
                "commit.gpgsign=false",
                *args,
            ],
            cwd=self.root,
        )

    def marker(self, *args):
        subprocess.check_output(
            [sys.executable, str(HERE / "marker.py"), str(self.m), *args], cwd=self.root
        )

    def call(self, op, who="O", fail=False, actual=None, **opts):
        args = [sys.executable, str(HERE / "companion.py"), str(self.m), op]
        if op != "status":
            args += ["--me", who]
        for k, v in opts.items():
            args += ["--" + k, str(v)]
        prior = self.db.read_bytes() if self.db.exists() else None
        p = subprocess.run(
            args,
            env=dict(os.environ, CODEX_THREAD_ID=actual or who),
            cwd=self.root,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 2 if fail else 0, (op, p.stdout, p.stderr))
        if fail:
            self.assertEqual(prior, self.db.read_bytes() if self.db.exists() else None)
        return json.loads(p.stdout)

    def appoint(self, a="A"):
        self.call("offer", next=a, note="No unlanded work")
        self.call("ready", a)
        self.call("pass", next=a)
        return self.call("confirm", a)

    def request(self, scope="decision"):
        return self.call(
            "request", scope=scope, note="Inspect the source and exceptions"
        )["pending"]

    def review(self, p, who="A", fail=False, **changes):
        report = dict(
            scope=p["scope"],
            tree=p["snapshot"]["tree"],
            verdict="pass",
            rival="missing row",
            test="anti-join",
            observed="zero unmatched",
            evidence="fixture line 1",
            limits="fixture",
            independence="no shared author",
            open=[],
            close=[],
        )
        report.update(changes)
        path = self.m.with_name("draft.json")
        path.write_text(json.dumps(report))
        return self.call("review", who, request=p["seq"], file=path, fail=fail)

    def test_expiry(self):
        import datetime as dt

        from companion import is_fresh

        day = dt.datetime(2026, 12, 19, tzinfo=dt.timezone.utc)
        self.assertTrue(
            is_fresh(day.isoformat(), day + dt.timedelta(hours=23, minutes=59))
        )
        self.assertFalse(is_fresh(day.isoformat(), day + dt.timedelta(hours=24)))
        self.assertFalse(is_fresh(day.isoformat(), day - dt.timedelta(seconds=1)))

    def test_two_switches(self):
        self.appoint()
        self.call("offer", next="B", note="rotate")
        with self.assertRaises(subprocess.CalledProcessError):
            self.marker("offer", "--me", "Parent", "--next", "Other")
        self.call("ready", "B")
        self.call("pass", next="B")
        self.call("cancel", next="B")
        self.call("confirm", "B", fail=True)
        self.marker("offer", "--me", "Parent", "--next", "Other")
        with self.assertRaises(subprocess.CalledProcessError):
            self.marker("ready", "--me", "Other", "--session", "A")
        self.marker("takeback", "--me", "Parent")
        self.assertEqual(self.call("status")["auditor"], "A")

    def test_rotation(self):
        self.assertFalse(self.call("status")["fresh"])
        self.assertFalse(self.db.exists())
        self.call("offer", next="O", note="same", fail=True)
        self.call("offer", next="A", note="first")
        self.call("pass", next="A", fail=True)
        self.call("ready", "B", fail=True)
        self.call("ready", "A", actual="O", fail=True)
        self.call("ready", "A")
        self.call("pass", next="A")
        self.call("confirm", "B", fail=True)
        self.call("confirm", "A")
        seq = self.review(self.request())["sequence"]
        self.call("check", scope="decision", review=seq)
        self.appoint("B")
        self.call("cancel", next="B", fail=True)
        self.call("request", scope="next", note="test", fail=True)
        self.call("archived", old="O", fail=True)
        self.call("archived", old="A")
        self.call("check", scope="decision", review=seq, fail=True)
        self.call("offer", next="A", note="reuse", fail=True)

    def test_evidence(self):
        self.appoint()
        p = self.request()
        self.review(p, who="O", fail=True)
        self.review(p, observed=" ", fail=True)
        self.review(p, scope="different", fail=True)
        self.review(p, tree="bogus", fail=True)
        self.review(p, verdict="fail", fail=True)
        self.review(p, verdict="qualified")
        self.call("check", scope="decision", review=p["seq"] + 1, fail=True)
        f = dict(
            id="R1",
            severity="blocking",
            issue="omitted item",
            evidence="record 4",
            resolution="restore item",
        )
        self.review(self.request(), verdict="fail", open=[f])
        self.appoint("B")
        self.assertEqual(self.call("archived", old="A")["blocking"], ["R1"])
        p = self.request()
        self.review(p, who="A", fail=True)
        self.review(p, "B", open=[f], fail=True)
        seq = self.review(p, "B")["sequence"]
        self.call("check", scope="decision", review=seq, fail=True)
        p = self.request()
        self.review(p, "B", close=[dict(id="R1")], fail=True)
        seq = self.review(p, "B", close=[dict(id="R1", retest="replayed 4 of 4")])[
            "sequence"
        ]
        self.call("check", scope="decision", review=seq)
        self.call("check", scope="publish", review=seq, fail=True)
        self.call("check", scope="decision", review=seq - 1, fail=True)

    def test_changed_checkout(self):
        self.appoint()
        (self.root / "work").write_text("uncommitted")
        p = self.request()
        (self.root / "new-file").write_text("extra")
        self.review(p, fail=True)
        self.call("withdraw", request=p["seq"], note="scope moved")
        seq = self.review(self.request())["sequence"]
        self.call("check", scope="decision", review=seq)
        self.git("add", "work")
        self.call("check", scope="decision", review=seq, fail=True)
        self.call("offer", next="B", note="check")
        (self.root / "work").write_text("more edits")
        self.call("ready", "B", fail=True)
        self.call("cancel", next="B")
        self.assertEqual(self.call("status")["auditor"], "A")

    def test_change_parent(self):
        self.appoint()
        self.marker("offer", "--me", "Parent", "--next", "New")
        self.call("offer", next="B", note="race", fail=True)
        self.marker("ready", "--me", "New", "--session", "N")
        self.marker("pass", "--me", "Parent", "--next", "New")
        self.call("rebind", "A", note="premature", fail=True)
        self.marker("confirm", "--me", "New")
        self.call("request", "N", scope="next", note="test", fail=True)
        self.call("rebind", "A", note="verified new parent")
        self.call("offer", "N", next="O", note="former parent", fail=True)
        self.call("request", "N", scope="next", note="test")

    def test_race_and_corruption(self):
        def race(x):
            return subprocess.run(
                [
                    sys.executable,
                    str(HERE / "companion.py"),
                    str(self.m),
                    "offer",
                    "--me",
                    "O",
                    "--next",
                    x,
                    "--note",
                    "first",
                ],
                env=dict(os.environ, CODEX_THREAD_ID="O"),
                cwd=self.root,
                capture_output=True,
            ).returncode

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(race, ["X", "Y"])), [0, 2])
        self.db.write_text(self.db.read_text().replace("first", "changed"))
        self.call("status", fail=True)

    def test_local_controller_wins(self):
        self.m.with_name("auditor.json").write_text("{}")
        self.call("offer", next="X", note="no override", fail=True)
        self.assertFalse(self.db.exists())


if __name__ == "__main__":
    unittest.main()
