#!/bin/bash
# Reference fix: replace the buggy modules with a spec-compliant implementation,
# then regenerate October.
set -euo pipefail

cp /solution/billing/*.py /app/billing/
cd /app
python -m billing.run --data-dir data --month 2026-10 --out invoices/2026-10.json
