#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
printf '0\n' > /logs/verifier/reward.txt
if PYTHONPATH=/app python /tests/test_outputs.py; then
  printf '1\n' > /logs/verifier/reward.txt
fi
