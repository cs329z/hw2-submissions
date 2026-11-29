#!/bin/bash
# Reference solution: install the implementation of /app/RULES.md, with the three unwritten
# practices as inferred from /app/history, and check it reproduces all three history months.
set -euo pipefail
cp /solution/reconcile.py /app/reconcile.py
for m in /app/history/*/; do
  python3 /app/reconcile.py --ledger "$m/ledger.csv" --bank "$m/bank.csv" \
    --rates "$m/rates.csv" --holidays "$m/holidays.txt" --out /tmp/out.json
  python3 - "$m" <<'EOF'
import json, sys
m = sys.argv[1]
assert json.load(open("/tmp/out.json")) == json.load(open(m + "signed_off_matches.json")), m
print("reproduces", m)
EOF
done
