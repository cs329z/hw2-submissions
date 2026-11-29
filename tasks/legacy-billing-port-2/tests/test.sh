#!/bin/bash
set -uo pipefail

# The port must stand on its own: the legacy binary is gone at grading time.
rm -rf /app/legacy

if python3 /tests/run_tests.py; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
