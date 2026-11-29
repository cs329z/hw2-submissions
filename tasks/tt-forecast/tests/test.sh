#!/bin/bash
# Verifier entry point: score the agent's predictions against the hidden results.
set -uo pipefail
mkdir -p /logs/verifier
if ! python3 /tests/check_outputs.py; then
  # Any crash in the checker counts as a failure, never as a pass.
  echo 0 > /logs/verifier/reward.txt
fi
