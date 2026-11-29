#!/bin/bash
# Oracle: install the reference reconcile.py, which was written from POLICY.md alone.
# The verifier then runs it on October and on the hidden November.
set -euo pipefail
cp "$(dirname "$0")/reconcile.py" /app/reconcile.py
