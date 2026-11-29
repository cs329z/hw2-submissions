#!/bin/bash
# Reference solution: replace the legacy script with one that follows the runbook, then run it.
set -euo pipefail

cp /solution/reconcile.py /app/reconcile.py
python3 /app/reconcile.py --data-dir /app/data --out /app/output/report.json
