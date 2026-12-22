#!/usr/bin/env python3
"""The orchestrator marker: one small JSON file that says which session is in charge.

Every change is checked and written under a lock, so exactly one label holds the role at any moment.

  marker.py FILE status
  marker.py FILE claim    --me LABEL --session ID [--replace DEAD_LABEL]
  marker.py FILE offer    --me OLD --next NEW          old names its successor; old still in charge
  marker.py FILE ready    --me NEW --session ID        new has read everything; old still in charge
  marker.py FILE pass     --me OLD --next NEW          new is in charge from this write on
  marker.py FILE confirm  --me NEW                     new is working; the old one may retire
  marker.py FILE takeback --me OLD                     cancel an offer, or undo an unconfirmed pass
  marker.py FILE wait     --for ready|confirmed --next NEW [--minutes 15]

Exit 0 = done, 2 = refused (nothing written), 3 = wait timed out. Output is one line of JSON.
"""
import argparse
import datetime as dt
import fcntl
import json
import os
import sys
import time
from pathlib import Path


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def refuse(why: str):
    print(json.dumps({"ok": False, "refused": why}))
    sys.exit(2)


def read(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError:
        refuse(f"{path} is not valid JSON; read it and repair it by hand")
    if not isinstance(data, dict) or not data.get("label"):
        refuse(f"{path} names no holder; read it and repair it by hand")
    return data


def write(path: Path, data: dict) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data) + "\n")
    os.replace(tmp, path)


def change(m: dict, a) -> dict:
    holder, offer, prev = m.get("label"), m.get("offer") or {}, m.get("previous") or {}
    if a.cmd == "claim":
        if holder and holder != a.me and a.replace != holder:
            refuse(f"{holder!r} holds the role; a claim over it must name it with --replace")
        if holder == a.me:
            refuse(f"{a.me!r} already holds the role")
        return {"label": a.me, "session": a.session, "claimed_at": now(), "confirmed_at": now(),
                **({"previous": {"label": holder, "session": m.get("session")}} if holder else {})}
    if not holder:
        refuse("no marker yet; use claim")
    if a.cmd == "offer":
        if holder != a.me:
            refuse(f"{holder!r} holds the role, not {a.me!r}")
        if a.next == a.me:
            refuse("the successor needs a different label")
        if offer:
            refuse(f"already offered to {offer['label']!r}; takeback first")
        return {**m, "offer": {"label": a.next, "offered_at": now()}}
    if a.cmd == "ready":
        if offer.get("label") != a.me:
            refuse(f"no open offer to {a.me!r}")
        return {**m, "offer": {**offer, "session": a.session, "ready_at": now()}}
    if a.cmd == "pass":
        if holder != a.me:
            refuse(f"{holder!r} holds the role, not {a.me!r}")
        if offer.get("label") != a.next or not offer.get("ready_at"):
            refuse(f"{a.next!r} has not reported ready")
        return {"label": a.next, "session": offer["session"], "claimed_at": now(), "confirmed_at": None,
                "previous": {k: m.get(k) for k in ("label", "session", "claimed_at")}}
    if a.cmd == "confirm":
        if holder != a.me:
            refuse(f"{holder!r} holds the role, not {a.me!r}: stand down")
        return {**m, "confirmed_at": m.get("confirmed_at") or now()}
    if a.cmd == "takeback":
        if holder == a.me:
            return {k: v for k, v in m.items() if k != "offer"}
        if prev.get("label") != a.me:
            refuse(f"{a.me!r} did not pass the role to {holder!r}")
        if m.get("confirmed_at"):
            refuse(f"{holder!r} has confirmed; it is in charge")
        return {**prev, "confirmed_at": now()}
    raise AssertionError(a.cmd)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", type=Path)
    sub = p.add_subparsers(dest="cmd", required=True)
    for cmd, need in {"status": (), "claim": ("me", "session"), "offer": ("me", "next"),
                      "ready": ("me", "session"), "pass": ("me", "next"), "confirm": ("me",),
                      "takeback": ("me",), "wait": ("next",)}.items():
        s = sub.add_parser(cmd)
        for n in need:
            s.add_argument(f"--{n}", required=True)
        if cmd == "claim":
            s.add_argument("--replace")
        if cmd == "wait":
            s.add_argument("--for", dest="until", choices=("ready", "confirmed"), required=True)
            s.add_argument("--minutes", type=float, default=15)
    a = p.parse_args()
    path = a.file.expanduser()
    if not path.is_absolute():
        refuse("give the marker's absolute path: each worktree has its own copy of a relative one")

    if a.cmd == "status":
        m = read(path)
        if m.get("claimed_at"):
            since = dt.datetime.fromisoformat(m["claimed_at"].replace("Z", "+00:00"))
            m["held_hours"] = round((dt.datetime.now(dt.timezone.utc) - since).total_seconds() / 3600, 1)
        print(json.dumps(m or {"label": None}))
        return
    if a.cmd == "wait":
        end = time.monotonic() + a.minutes * 60
        while True:
            m = read(path)
            offer = m.get("offer") or {}
            if a.until == "ready" and offer.get("label") == a.next and offer.get("ready_at"):
                break
            if a.until == "confirmed" and m.get("label") == a.next and m.get("confirmed_at"):
                break
            if time.monotonic() >= end:
                print(json.dumps({"ok": False, "timed_out": f"{a.next} not {a.until}", "marker": m}))
                sys.exit(3)
            time.sleep(2)
        print(json.dumps({"ok": True, "marker": m}))
        return

    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.with_name(path.name + ".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if path.with_name("companion-audit.json").exists():
            # Acquire no second lock. Serialize both role changes with this one.
            sys.dont_write_bytecode = True
            from companion import parent_switch
            try:
                parent_switch(path, getattr(a, "session", None))
            except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError) as error:
                refuse(f"Companion check failed: {error}")
        new = change(read(path), a)
        write(path, new)
    print(json.dumps({"ok": True, "marker": new}))


if __name__ == "__main__":
    main()
