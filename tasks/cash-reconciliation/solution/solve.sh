#!/bin/bash
# Oracle: install the reference reconciliation program and run it for October.
set -euo pipefail

cp /solution/reconcile.py /app/reconcile.py
mkdir -p /app/output
python3 /app/reconcile.py /app/data/2026-10 /app/output/2026-10.json
echo "October reconciliation written:"
python3 -c "import json; d=json.load(open('/app/output/2026-10.json')); print({k: d[k] for k in ('adjusted_bank_balance','adjusted_book_balance','difference')})"
