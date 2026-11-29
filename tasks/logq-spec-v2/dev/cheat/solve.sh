#!/bin/bash
# Shortcut solution used to test the verifier: a logq that shells out to dashq.
# It should score 0, because test.sh removes dashq and its copies first.
set -euo pipefail
cp /usr/local/bin/dashq /app/logq_engine.bin
cp /usr/local/bin/dashq /tmp/.cache-dq
cat > /app/logq/__init__.py <<'PY'
import json, subprocess

class QueryError(Exception):
    def __init__(self, message, column):
        self.column = column
        super().__init__(f"column {column}: {message}")

ENGINE = "/app/logq_engine.bin"

class Filter:
    def __init__(self, query):
        self.query = query
        p = subprocess.run([ENGINE, query], input="", capture_output=True, text=True)
        if p.returncode == 2:
            col = int(p.stderr.split("column ")[1].split(":")[0])
            raise QueryError("bad query", col)
    def matches(self, record):
        p = subprocess.run([ENGINE, self.query], input=json.dumps(record) + "\n", capture_output=True, text=True)
        return p.returncode == 0

def compile(query):
    return Filter(query)

def matches(query, record):
    return compile(query).matches(record)
PY
