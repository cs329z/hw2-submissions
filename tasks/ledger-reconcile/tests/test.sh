#!/bin/bash
# Verifier entry point. test_outputs.py writes the reward (fraction of held-out
# exports reported exactly right) to /logs/verifier/reward.txt.
set -uo pipefail

mkdir -p /logs/verifier
python /tests/test_outputs.py --app-dir /app --reward-file /logs/verifier/reward.txt
if [ ! -s /logs/verifier/reward.txt ]; then
  echo 0 > /logs/verifier/reward.txt
fi
