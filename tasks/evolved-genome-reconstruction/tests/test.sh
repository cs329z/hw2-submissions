#!/bin/bash
# Verifier entry point: reward 1 only if the agent's tool reconstructs every
# hidden evolved line exactly. Diagnostics go to the test log and
# /logs/verifier/details.json.
set -uo pipefail

mkdir -p /logs/verifier
if python3 /tests/verify.py; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
