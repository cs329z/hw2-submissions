#!/bin/bash
# Oracle: adjudicate every pending claim with the reference engine, via the claims CLI.
set -euo pipefail

python3 /solution/adjudicate.py /app/claims.db
claims queue
