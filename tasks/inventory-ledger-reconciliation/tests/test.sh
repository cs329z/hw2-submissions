#!/bin/bash
# Verifier entry point: compare /app/output to the hidden expected output.
set -uo pipefail

mkdir -p /logs/verifier
if python3 /tests/verify.py /app/output /tests/expected; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
