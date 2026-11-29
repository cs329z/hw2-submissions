#!/bin/bash
# Oracle: run the reference reconciler on the task data.
set -euo pipefail

python3 /solution/reconcile.py /app/data /app/output
