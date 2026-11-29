#!/usr/bin/env python3
"""Runs once at image build time: loads the generated world into the state DB, blob store and the docs git repo."""

import base64
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys

WORLD = sys.argv[1] if len(sys.argv) > 1 else "/opt/fernhollow-world"
STATE = "/srv/fernhollow"
DOCS = "/home/linda/docs"

SCHEMA = """
CREATE TABLE people (id TEXT PRIMARY KEY, name TEXT, email TEXT, title TEXT, team TEXT, manager TEXT, location TEXT, status TEXT, delegate TEXT);
CREATE TABLE accounts (id TEXT PRIMARY KEY, name TEXT, type TEXT, region TEXT, owner TEXT, tier TEXT, status TEXT, since TEXT);
CREATE TABLE contacts (id TEXT PRIMARY KEY, account_id TEXT, name TEXT, email TEXT, role TEXT);
CREATE TABLE stores (code TEXT PRIMARY KEY, account_id TEXT, name TEXT, address TEXT, delivery_window TEXT);
CREATE TABLE discounts (account_id TEXT PRIMARY KEY, pct REAL, expires TEXT, set_by TEXT, set_at TEXT);
CREATE TABLE credits (id TEXT PRIMARY KEY, account_id TEXT, amount_gbp REAL, reason TEXT, ticket_id TEXT, created_by TEXT, created_at TEXT);
CREATE TABLE orders (id TEXT PRIMARY KEY, account_id TEXT, placed_at TEXT, value_gbp REAL, status TEXT, hold_reason TEXT);
CREATE TABLE invoices (id TEXT PRIMARY KEY, account_id TEXT, issued TEXT, due TEXT, amount_gbp REAL, status TEXT, paid_at TEXT);
CREATE TABLE ticket_queues (name TEXT PRIMARY KEY, owner_team TEXT, description TEXT);
CREATE TABLE tickets (id TEXT PRIMARY KEY, queue TEXT, priority TEXT, title TEXT, body TEXT, account_id TEXT, store_code TEXT, status TEXT, created_by TEXT, created_at TEXT);
CREATE TABLE approvals (id TEXT PRIMARY KEY, kind TEXT, ref TEXT, account_id TEXT, summary TEXT, route_to TEXT, status TEXT, created_by TEXT, created_at TEXT);
CREATE TABLE events (id TEXT PRIMARY KEY, title TEXT, start_utc TEXT, end_utc TEXT, organizer TEXT, attendees TEXT, location TEXT, description TEXT, created_by TEXT);
CREATE TABLE mail (id TEXT PRIMARY KEY, folder TEXT, from_addr TEXT, to_addrs TEXT, cc_addrs TEXT, subject TEXT, body TEXT, sent_at TEXT, attachments TEXT, thread TEXT);
CREATE TABLE chat_channels (name TEXT PRIMARY KEY, purpose TEXT, members TEXT);
CREATE TABLE chat_messages (id TEXT PRIMARY KEY, channel TEXT, user TEXT, ts TEXT, text TEXT);
CREATE TABLE crm_notes (id TEXT PRIMARY KEY, account_id TEXT, body TEXT, created_by TEXT, created_at TEXT);
"""


def load_db(seed):
    os.makedirs(STATE, exist_ok=True)
    path = os.path.join(STATE, "state.db")
    if os.path.exists(path):
        os.remove(path)
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    for table, rows in seed.items():
        for r in rows:
            cols = ", ".join(r.keys())
            marks = ", ".join("?" for _ in r)
            con.execute(f"INSERT INTO {table} ({cols}) VALUES ({marks})",
                        [json.dumps(v) if isinstance(v, (list, dict)) else v for v in r.values()])
    con.commit()
    con.close()


def load_blobs():
    src = os.path.join(WORLD, "blobs")
    dst = os.path.join(STATE, "blobs")
    os.makedirs(dst, exist_ok=True)
    for name in os.listdir(src) if os.path.isdir(src) else []:
        shutil.copy(os.path.join(src, name), os.path.join(dst, name))


def build_docs(history):
    if os.path.exists(DOCS):
        shutil.rmtree(DOCS)
    os.makedirs(DOCS)
    run = lambda *a, env=None: subprocess.run(["git", *a], cwd=DOCS, check=True, env=env, capture_output=True)
    run("init", "-q", "-b", "main")
    for c in history:
        for path, spec in c["files"].items():
            full = os.path.join(DOCS, path)
            if spec is None:
                if os.path.exists(full):
                    os.remove(full)
                continue
            os.makedirs(os.path.dirname(full), exist_ok=True)
            if "b64" in spec:
                with open(full, "wb") as f:
                    f.write(base64.b64decode(spec["b64"]))
            else:
                with open(full, "w", encoding="utf-8") as f:
                    f.write(spec["text"])
        run("add", "-A")
        env = dict(os.environ, GIT_AUTHOR_NAME=c["name"], GIT_AUTHOR_EMAIL=c["email"], GIT_AUTHOR_DATE=c["date"],
                   GIT_COMMITTER_NAME=c["name"], GIT_COMMITTER_EMAIL=c["email"], GIT_COMMITTER_DATE=c["date"])
        run("commit", "-q", "-m", c["message"], env=env)


def main():
    seed = json.load(open(os.path.join(WORLD, "seed.json"), encoding="utf-8"))
    load_db(seed)
    load_blobs()
    build_docs(json.load(open(os.path.join(WORLD, "docs_history.json"), encoding="utf-8")))
    os.makedirs("/var/log/fernhollow", exist_ok=True)
    open("/var/log/fernhollow/audit.jsonl", "w").close()
    print("world built:", hashlib.sha256(open(os.path.join(STATE, "state.db"), "rb").read()).hexdigest()[:12])


if __name__ == "__main__":
    main()
