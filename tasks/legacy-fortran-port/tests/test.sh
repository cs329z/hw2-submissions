#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
# verify.py writes /logs/verifier/reward.txt (0 or 1) and metrics.json itself;
# fall back to 0 if it crashes before doing so.
if ! python /tests/verify.py; then
  echo 0 > /logs/verifier/reward.txt
fi
