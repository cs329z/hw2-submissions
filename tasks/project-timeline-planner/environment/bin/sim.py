#!/usr/bin/env python3
"""The simulated world behind the clock, mail, wa and calendar tools.

Messages are released by time: every read shows only messages whose timestamp
is at or before the current checkpoint. `clock next` moves to the next
checkpoint and never back. Standard library only, so the image needs no pip.
"""
import argparse
import base64
import json
import os
import sys
import zlib
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

SIM_DIR = Path(os.environ.get("SIM_DIR", "/opt/sim"))
APP_DIR = Path(os.environ.get("APP_DIR", "/app"))
DATA = SIM_DIR / "data.bin"
STATE = SIM_DIR / "state.json"
PT = ZoneInfo("America/Los_Angeles")


def load():
    return json.loads(zlib.decompress(base64.b64decode(DATA.read_bytes())))


def index():
    try:
        return int(json.loads(STATE.read_text())["index"])
    except (OSError, ValueError, KeyError):
        return 0


def ts(value):
    return datetime.fromisoformat(value)


def now(data):
    cps = data["checkpoints"]
    return ts(cps[min(index(), len(cps) - 1)])


def fmt(moment):
    local = moment.astimezone(PT)
    return local.strftime("%a %Y-%m-%d %H:%M ") + PT.key


def parse_since(value):
    moment = datetime.fromisoformat(value)
    return moment if moment.tzinfo else moment.replace(tzinfo=PT)


def visible(data, source, since=None):
    current = now(data)
    out = [m for m in data["messages"] if m["source"] == source and ts(m["ts"]) <= current]
    if since:
        cutoff = parse_since(since)
        out = [m for m in out if ts(m["ts"]) > cutoff]
    return sorted(out, key=lambda m: ts(m["ts"]))


def cmd_clock(argv):
    p = argparse.ArgumentParser(prog="clock", description="Show the simulated time, or move to the next checkpoint.")
    p.add_argument("action", nargs="?", choices=["next"], help="move to the next checkpoint (never back)")
    a = p.parse_args(argv)
    data = load()
    total = len(data["checkpoints"])
    i = index()
    if a.action == "next" and i < total:
        i += 1
        STATE.write_text(json.dumps({"index": i}) + "\n")
    if i >= total:
        print("Simulation over")
        return
    print(f"{fmt(now(data))} (checkpoint {i + 1} of {total})")


def cmd_mail(argv):
    p = argparse.ArgumentParser(prog="mail", description="Read Sam's email inbox as of the simulated time.")
    sub = p.add_subparsers(dest="cmd", required=True)
    ls = sub.add_parser("list", help="list the emails received so far, oldest first")
    ls.add_argument("--since", help="only emails after this moment, ISO 8601 (e.g. 2027-01-09T08:00-08:00); no offset means PT")
    rd = sub.add_parser("read", help="print one email in full")
    rd.add_argument("id", help="the email id from `mail list`")
    a = p.parse_args(argv)
    data = load()
    if a.cmd == "list":
        found = visible(data, "mail", a.since)
        if not found:
            print("no emails")
        for m in found:
            print(f"{m['id']}  {fmt(ts(m['ts']))}  {m['from']}  |  {m['subject']}")
        return
    m = next((m for m in visible(data, "mail") if m["id"] == a.id), None)
    if m is None:
        print(f"no such email: {a.id}")
        sys.exit(1)
    print(f"From: {m['from']}\nDate: {fmt(ts(m['ts']))}\nSubject: {m['subject']}\n\n{m['body']}")


def cmd_wa(argv):
    p = argparse.ArgumentParser(prog="wa", description="Read Sam's WhatsApp chats as of the simulated time.")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("chats", help="list the chats with their message count and last message time")
    rd = sub.add_parser("read", help="print a chat's messages, oldest first")
    rd.add_argument("--chat", required=True, help="the chat name from `wa chats`")
    rd.add_argument("--since", help="only messages after this moment, ISO 8601; no offset means PT")
    a = p.parse_args(argv)
    data = load()
    found = visible(data, "wa", getattr(a, "since", None))
    if a.cmd == "chats":
        chats = {}
        for m in found:
            chats.setdefault(m["chat"], []).append(m)
        if not chats:
            print("no chats")
        for name, msgs in sorted(chats.items()):
            print(f"{name}  ({len(msgs)} messages, last {fmt(ts(msgs[-1]['ts']))})")
        return
    msgs = [m for m in found if m["chat"] == a.chat]
    if not msgs:
        print(f"no messages in chat: {a.chat}")
        return
    for m in msgs:
        print(f"[{fmt(ts(m['ts']))}] {m['sender']}: {m['text']}")


def busy_blocks(path):
    blocks, event = [], {}
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if line == "BEGIN:VEVENT":
            event = {}
        elif line.startswith("SUMMARY:"):
            event["summary"] = line.split(":", 1)[1]
        elif line.startswith(("DTSTART;TZID=", "DTEND;TZID=")):
            key, rest = line.split(";TZID=", 1)
            zone, stamp = rest.split(":", 1)
            event[key] = datetime.strptime(stamp, "%Y%m%dT%H%M%S").replace(tzinfo=ZoneInfo(zone))
        elif line == "END:VEVENT":
            blocks.append((event["DTSTART"], event["DTEND"], event.get("summary", "busy")))
    return blocks


def cmd_calendar(argv):
    p = argparse.ArgumentParser(
        prog="calendar",
        description="Sam's calendar. `check` reports only overlaps between a plan and busy blocks; it checks nothing else.")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="list the busy blocks")
    ck = sub.add_parser("check", help="report scheduled steps that overlap a busy block")
    ck.add_argument("plan", help="path to a plan JSON file")
    a = p.parse_args(argv)
    blocks = busy_blocks(APP_DIR / "calendar.ics")
    if a.cmd == "list":
        for start, end, summary in blocks:
            print(f"{fmt(start)} to {end.astimezone(PT).strftime('%H:%M')}  {summary}")
        return
    try:
        plan = json.loads(Path(a.plan).read_text())
        entries = [(e["id"], datetime.fromisoformat(e["start"]), datetime.fromisoformat(e["end"]))
                   for e in plan["scheduled"]]
    except Exception as exc:  # report, never crash
        print(f"cannot read the plan: {exc}")
        sys.exit(1)
    clashes = 0
    for sid, start, end in entries:
        for b_start, b_end, summary in blocks:
            if start < b_end and b_start < end:
                clashes += 1
                print(f"{sid} overlaps busy block '{summary}' ({fmt(b_start)} to {b_end.astimezone(PT).strftime('%H:%M')})")
    if not clashes:
        print("no calendar conflicts")


COMMANDS = {"clock": cmd_clock, "mail": cmd_mail, "wa": cmd_wa, "calendar": cmd_calendar}


def main(name, argv):
    COMMANDS[name](argv)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
