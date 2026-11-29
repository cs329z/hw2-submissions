#!/bin/bash
# Reference solution: patch the eight places where /app/ledger breaks SPEC.md
# (see fixes.py for each change), then make sure the existing unit tests pass
# and the March sample matches accounting's report.
set -euo pipefail

python /solution/fixes.py /app

cd /app
python -m unittest -q
python -m ledger \
  --events data/2026-03/events.jsonl \
  --rates data/2026-03/rates.csv \
  --output /tmp/march.json
python - <<'PY'
import json
got = json.load(open("/tmp/march.json"))
want = json.load(open("/app/data/2026-03/expected_report.json"))
assert got == want, "March report still differs from accounting's"
print("March report matches accounting's.")
PY
