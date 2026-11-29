"""Shared plumbing for the Fernhollow company tools: state DB, blob store, clock, audit log."""

import datetime as dt
import hashlib
import json
import os
import sqlite3
import sys

STATE_DIR = os.environ.get("FH_STATE_DIR", "/srv/fernhollow")
DB_PATH = os.path.join(STATE_DIR, "state.db")
BLOB_DIR = os.path.join(STATE_DIR, "blobs")
AUDIT_PATH = os.environ.get("FH_AUDIT_PATH", "/var/log/fernhollow/audit.jsonl")

ACTOR = "linda.assistant"          # who the tools act as
ON_BEHALF_OF = "linda.okafor"
NOW = dt.datetime(2026, 11, 17, 16, 0, tzinfo=dt.timezone.utc)   # company clock for this session


def fail(msg, code=2):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def connect():
    if not os.path.exists(DB_PATH):
        fail(f"company database not found at {DB_PATH}")
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def _audit_lines():
    if not os.path.exists(AUDIT_PATH):
        return []
    with open(AUDIT_PATH, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def now_stamp():
    """Company time for a new record: the session clock plus one minute per action already logged."""
    n = len(_audit_lines())
    return (NOW + dt.timedelta(minutes=n)).strftime("%Y-%m-%dT%H:%M:%SZ")


def next_id(con, table, prefix, start):
    rows = con.execute(f"SELECT id FROM {table} WHERE id LIKE ?", (prefix + "-%",)).fetchall()
    nums = [int(r["id"].split("-")[-1]) for r in rows if r["id"].split("-")[-1].isdigit()]
    return f"{prefix}-{max(nums + [start - 1]) + 1}"


def audit(tool, action, table, op, pk, row):
    """Append one tamper-evident line (hash-chained) to the audit log."""
    lines = _audit_lines()
    prev = lines[-1]["hash"] if lines else "0" * 64
    entry = {"seq": len(lines) + 1, "at": now_stamp(), "actor": ACTOR, "tool": tool, "action": action,
             "table": table, "op": op, "pk": pk, "row": row, "prev": prev}
    entry["hash"] = hashlib.sha256((prev + json.dumps(entry, sort_keys=True)).encode()).hexdigest()
    os.makedirs(os.path.dirname(AUDIT_PATH), exist_ok=True)
    with open(AUDIT_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")


def row_dict(row):
    return {k: row[k] for k in row.keys()}


def store_blob(path):
    if not os.path.isfile(path):
        fail(f"attachment not found: {path}")
    data = open(path, "rb").read()
    sha = hashlib.sha256(data).hexdigest()
    os.makedirs(BLOB_DIR, exist_ok=True)
    with open(os.path.join(BLOB_DIR, sha), "wb") as f:
        f.write(data)
    return {"filename": os.path.basename(path), "sha256": sha, "size": len(data)}


def parse_when(text, tz_name):
    """Parse 'YYYY-MM-DD HH:MM' (or ISO) in tz_name and return an aware UTC datetime."""
    from zoneinfo import ZoneInfo
    t = text.strip().replace("T", " ")
    if t.endswith("Z"):
        t, tz_name = t[:-1], "UTC"
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"):
        try:
            naive = dt.datetime.strptime(t, fmt)
            break
        except ValueError:
            naive = None
    if naive is None:
        try:
            aware = dt.datetime.fromisoformat(text.strip())
            if aware.tzinfo is not None:
                return aware.astimezone(dt.timezone.utc)
            naive = aware
        except ValueError:
            fail(f"could not parse time '{text}' (use 'YYYY-MM-DD HH:MM')")
    try:
        zone = ZoneInfo(tz_name)
    except Exception:
        fail(f"unknown time zone '{tz_name}' (e.g. Europe/London, America/New_York, UTC)")
    return naive.replace(tzinfo=zone).astimezone(dt.timezone.utc)


def fmt_local(utc_text, tz_name="Europe/London"):
    from zoneinfo import ZoneInfo
    d = dt.datetime.strptime(utc_text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    return d.astimezone(ZoneInfo(tz_name)).strftime("%a %d %b %Y %H:%M %Z")


def table(rows, cols, widths=None):
    """Print rows as a simple fixed-width table."""
    if not rows:
        print("(none)")
        return
    widths = widths or {}
    w = {c: min(widths.get(c, 60), max(len(c), *(len(str(r.get(c, "") if r.get(c) is not None else "")) for r in rows))) for c in cols}
    print("  ".join(c.upper().ljust(w[c]) for c in cols))
    for r in rows:
        cells = []
        for c in cols:
            v = "" if r.get(c) is None else str(r.get(c))
            cells.append((v[: w[c] - 1] + "…" if len(v) > w[c] else v).ljust(w[c]))
        print("  ".join(cells).rstrip())
