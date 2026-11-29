#!/bin/bash
set -euo pipefail
mkdir -p /app/submission
cp /solution/precompute_nfps.py /solution/nfp_pack_solver.py /solution/search_nfp_orders.py /app/submission/
cp /solution/run_oracle.py /app/solve.py
python /app/solve.py
