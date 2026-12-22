#!/usr/bin/env python3
"""Private companion auditor ledger for a Git checkout. Run from its main root."""

import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path


# A local consistency check, not authentication or a substitute for host observation.
def require(test, reason):
    if not test:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()


def git(*args):
    return subprocess.check_output(["git", *args], stderr=subprocess.PIPE)


def snapshot():
    """Pin HEAD plus actual changed, staged and untracked non-ignored work."""
    rev = git("rev-parse", "HEAD").decode().strip()
    require(not git("ls-files", "-u"), "unresolved Git conflict")
    staged = git("diff", "--cached", "--raw", "--no-abbrev", "-z", "HEAD")
    paths = git("diff", "--no-ext-diff", "--no-renames", "--name-only", "-z", "HEAD")
    paths += git("ls-files", "--others", "--exclude-standard", "-z")
    rows = []
    for name in sorted(set(paths.split(b"\0")) - {b""}):
        p = Path(os.fsdecode(name))
        require(not p.is_symlink(), "review changed symlinks separately")
        if p.exists():
            require(
                stat.S_ISREG(p.stat().st_mode), "unsupported changed file or submodule"
            )
            rows.append([str(p), p.stat().st_mode, digest(p.read_bytes())])
        else:
            rows.append([str(p), "deleted"])
    return {
        "head": rev,
        "changes": len(rows),
        "tree": digest(canonical([rev, digest(staged), rows])),
    }


def nonempty(obj, *fields):
    require(
        isinstance(obj, dict)
        and all(isinstance(obj.get(f), str) and obj[f].strip() for f in fields),
        "required text: " + ", ".join(fields),
    )


def blank():
    return dict(
        holder=None,
        since=None,
        parent=None,
        transition=None,
        retired=[],
        parents=[],
        pending=None,
        last=None,
        findings={},
        reviews=0,
    )


def apply(s, e):
    """Replay the same invariants on every read. No edit or delete operations."""
    op, who, parent = e["op"], e["actor"], e["parent"]
    nonempty(e, "actor", "parent", "at")
    h, t = s["holder"], s["transition"]
    require(parent != h and parent not in s["retired"], "roles must differ")
    if parent not in s["parents"]:
        s["parents"].append(parent)
    if op in ("ready", "confirm"):
        require(t and who == t["next"] and who != parent, "wrong incoming auditor")
    elif op in ("review", "rebind"):
        require(h and who == h and who != parent, "only the confirmed auditor")
    else:
        require(who == parent, "only the confirmed orchestrator")
    if s["parent"] and parent != s["parent"]:
        require(op == "rebind" and not t, "auditor must acknowledge the new parent")
    if op == "rebind":
        require(s["parent"] != parent and not t, "no parent change or transfer pending")
        nonempty(e, "note")
        s.update(parent=parent, last=None)
    elif op == "offer":
        nonempty(e, "next", "note")
        require(
            not t and e["next"] not in [h, *s["parents"], *s["retired"]],
            "invalid successor or active transfer",
        )
        s.update(
            parent=parent,
            transition=dict(
                phase="offered",
                next=e["next"],
                old=h,
                note=e["note"],
                snapshot=e["snapshot"],
            ),
            last=None,
        )
    elif op in ("ready", "pass", "confirm"):
        before, after = {
            "ready": ("offered", "ready"),
            "pass": ("ready", "passed"),
            "confirm": ("passed", "confirmed"),
        }[op]
        require(
            t and t["phase"] == before and e["next"] == t["next"],
            "wrong transfer step or session",
        )
        require(
            t["snapshot"] == e["snapshot"],
            "checkout moved during transfer, reconcile and cancel",
        )
        t["phase"] = after
        if op == "confirm":
            s.update(holder=who, since=e["at"])
            if not t["old"]:
                s["transition"] = None
    elif op == "cancel":
        require(
            t and t["phase"] != "confirmed" and t["next"] == e["next"],
            "no matching unconfirmed transfer",
        )
        s["transition"] = None
        if not h:
            s["parent"] = None
    elif op == "archived":
        require(
            t and t["phase"] == "confirmed" and t["old"] == e["old"] and t["next"] == h,
            "check the retired ID and confirmation",
        )
        s["retired"].append(e["old"])
        s["transition"] = None
    else:
        require(h and not t, "no settled pair")
        if op == "request":
            nonempty(e, "scope", "note")
            require(not s["pending"], "finish or withdraw pending request first")
            s.update(pending=e, last=None)
        elif op == "withdraw":
            nonempty(e, "note")
            require(
                s["pending"] and e["request"] == s["pending"]["seq"], "wrong request"
            )
            s.update(pending=None, last=None)
        elif op == "review":
            p = s["pending"]
            require(
                p
                and p["seq"] == e["request"]
                and e["snapshot"] == p["snapshot"]
                and p["parent"] == parent,
                "stale or missing request, withdraw and re-request",
            )
            report = e["report"]
            nonempty(
                report,
                "scope",
                "tree",
                "verdict",
                "rival",
                "test",
                "observed",
                "evidence",
                "limits",
                "independence",
            )
            require(
                report["scope"] == p["scope"]
                and report["tree"] == p["snapshot"]["tree"],
                "wrong scope or reviewed tree",
            )
            require(
                report["verdict"] in ("pass", "qualified", "inconclusive", "fail"),
                "invalid verdict",
            )
            for field in ("open", "close"):
                require(
                    isinstance(report.get(field), list), "missing open or close list"
                )
            for item in report["close"]:
                nonempty(item, "id", "retest")
                f = s["findings"].get(item["id"])
                require(f and "closed" not in f, "unknown or already closed finding")
                f.update(closed=e["seq"], retest=item["retest"])
            for item in report["open"]:
                nonempty(item, "id", "severity", "issue", "evidence", "resolution")
                require(item["id"] not in s["findings"], "finding ID already used")
                require(
                    item["severity"] in ("blocking", "advisory"), "unknown severity"
                )
                s["findings"][item["id"]] = {
                    k: item[k] for k in ("severity", "issue", "evidence", "resolution")
                }
            require(
                report["verdict"] not in ("fail", "inconclusive") or blockers(s),
                "record why the decision stays blocked",
            )
            s.update(last=e, pending=None, reviews=s["reviews"] + 1)
        else:
            raise ValueError("unknown operation")


def blockers(s):
    return [
        k
        for k, v in s["findings"].items()
        if "closed" not in v and v["severity"] == "blocking"
    ]


def commit(path, data):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


def replay(db, bound):
    ledger = (
        json.loads(db.read_text()) if db.exists() else dict(binding=bound, events=[])
    )
    require(ledger["binding"] == bound, "wrong project or marker")
    s = blank()
    tail = digest(canonical(bound))
    events = ledger["events"]
    for n, row in enumerate(events, 1):
        e = row["event"]
        require(
            e["seq"] == n
            and e["previous"] == tail
            and row["digest"] == digest(canonical(e)),
            "audit history damaged, restore from verified evidence",
        )
        apply(s, e)
        tail = row["digest"]
    return ledger, s, tail


def parent_switch(marker, candidate):
    """Caller holds the same lock as the companion ledger."""
    db = marker.with_name("companion-audit.json")
    if not db.exists():
        return
    require(not db.is_symlink(), "unsafe ledger path")
    binding = json.loads(db.read_text())["binding"]
    require(binding[1] == str(marker.resolve()), "wrong parent marker")
    _, s, _ = replay(db, binding)
    require(not s["transition"], "finish auditor handover first")
    require(
        not candidate or candidate not in [s["holder"], *s["retired"]],
        "auditor cannot become parent",
    )


def is_fresh(since, now):
    if not since:
        return False
    age = now - dt.datetime.fromisoformat(since)
    return dt.timedelta() <= age < dt.timedelta(hours=24)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "marker", type=Path, help="absolute path to the orchestrator marker"
    )
    subs = parser.add_subparsers(dest="op", required=True)
    for name, keys in {
        "status": (),
        "offer": ("next", "note"),
        "ready": (),
        "pass": ("next",),
        "confirm": (),
        "archived": ("old",),
        "cancel": ("next",),
        "rebind": ("note",),
        "request": ("scope", "note"),
        "withdraw": ("request", "note"),
        "review": ("request", "file"),
        "check": ("scope", "review"),
    }.items():
        sub = subs.add_parser(name)
        if name != "status":
            sub.add_argument("--me", required=True)
        for k in keys:
            sub.add_argument(
                "--" + k, type=int if k in ("request", "review") else str, required=True
            )
    args = parser.parse_args()
    marker = args.marker.expanduser()
    root = Path.cwd().resolve()
    require(
        marker.is_absolute()
        and marker == marker.resolve()
        and marker.is_relative_to(root),
        "use the real absolute marker path inside this checkout",
    )
    require(
        Path(os.fsdecode(git("rev-parse", "--show-toplevel").strip())).resolve()
        == root,
        "run from the project root",
    )
    require(
        Path(os.fsdecode(git("rev-parse", "--git-common-dir").strip())).resolve()
        == root / ".git",
        "use the main checkout",
    )
    db = marker.with_name("companion-audit.json")
    lock = marker.with_name(marker.name + ".lock")
    require(
        not (root / "proof/auditor.py").exists()
        and not marker.with_name("auditor.json").exists(),
        "existing auditor controller or marker, follow the project protocol",
    )
    require(
        marker != db and not db.is_symlink() and not lock.is_symlink(),
        "unsafe state path",
    )
    for file in (marker, db, lock):
        require(
            subprocess.run(["git", "check-ignore", "-q", str(file)]).returncode == 0,
            "marker, lock and ledger must be Git-ignored",
        )
    read_only = args.op in ("status", "check")
    require(marker.is_file() and lock.is_file(), "missing established marker or lock")
    with lock.open("r") as guard:
        fcntl.flock(guard, fcntl.LOCK_SH if read_only else fcntl.LOCK_EX)
        m = json.loads(marker.read_text())
        nonempty(m, "session", "label", "confirmed_at", "claimed_at")
        parent = m["session"]
        bound = [str(root), str(marker)]
        ledger, s, tail = replay(db, bound)
        events = ledger["events"]
        now = dt.datetime.now(dt.timezone.utc)

        if args.op != "status":
            require(
                not any(
                    v != v.strip() or not v
                    for v in (parent, args.me, getattr(args, "next", "-"))
                ),
                "invalid session ID",
            )
            require(not m.get("offer"), "parent transfer in progress")
            if os.getenv("CODEX_THREAD_ID"):
                require(os.environ["CODEX_THREAD_ID"] == args.me, "wrong Codex session")
            if args.op in ("check", "request", "review"):
                require(is_fresh(s["since"], now), "missing or expired auditor")
            if args.op == "check":
                last = s["last"]
                require(
                    args.me == parent == s["parent"]
                    and not s["transition"]
                    and not s["pending"]
                    and last
                    and last["actor"] == s["holder"]
                    and last["seq"] == args.review,
                    "no matching settled review",
                )
                require(
                    not blockers(s)
                    and last["report"]["verdict"] == "pass"
                    and last["report"]["scope"] == args.scope
                    and last["snapshot"] == snapshot(),
                    "blocked, qualified, stale or wrong scope",
                )
            else:
                e = dict(
                    seq=len(events) + 1,
                    previous=tail,
                    op=args.op,
                    actor=args.me,
                    parent=parent,
                    at=now.isoformat(),
                )
                for k in ("next", "note", "old", "scope", "request"):
                    if hasattr(args, k):
                        e[k] = getattr(args, k)
                if args.op in (
                    "offer",
                    "ready",
                    "pass",
                    "confirm",
                    "request",
                    "review",
                ):
                    e["snapshot"] = snapshot()
                if args.op in ("ready", "confirm"):
                    e["next"] = args.me
                if args.op == "review":
                    e["report"] = json.loads(Path(args.file).read_text())
                apply(s, e)
                tail = digest(canonical(e))
                events.append(dict(event=e, digest=tail))
                commit(db, ledger)
        return dict(
            operation=args.op,
            parent=parent,
            parent_changing=bool(m.get("offer")),
            bound_parent=s["parent"],
            auditor=s["holder"],
            since=s["since"],
            fresh=is_fresh(s["since"], now),
            transfer=s["transition"],
            pending=s["pending"],
            last=s["last"],
            blocking=blockers(s),
            open={k: v for k, v in s["findings"].items() if "closed" not in v},
            sequence=len(events),
            digest=tail,
            ledger=str(db),
        )


if __name__ == "__main__":
    try:
        print(json.dumps(main(), ensure_ascii=False))
    except (
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        OSError,
        subprocess.CalledProcessError,
    ) as error:
        print(json.dumps({"refused": str(error)}))
        sys.exit(2)
