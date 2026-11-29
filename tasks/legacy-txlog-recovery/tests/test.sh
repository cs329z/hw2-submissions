#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
# -I: isolated mode, so nothing the agent put on PYTHONPATH or in the CWD is imported by the grader.
if python3 -I /tests/verify.py; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
