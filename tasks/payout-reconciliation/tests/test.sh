#!/bin/bash
# Verifier entry point. Always writes the reward, overwriting anything the agent may have left there.
set -uo pipefail
mkdir -p /logs/verifier

if python3 /tests/test_outputs.py; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
