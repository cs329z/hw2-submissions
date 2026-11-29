#!/bin/bash
# Verifier entry point: reward 1 only if every check passes.
set -uo pipefail
mkdir -p /logs/verifier
if python /tests/test_outputs.py; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
