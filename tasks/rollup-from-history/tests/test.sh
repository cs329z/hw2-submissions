#!/bin/bash
set -uo pipefail

# Only this script decides the reward: remove any reward file left behind by the agent.
rm -f /logs/verifier/reward.json

if python3 /tests/test_outputs.py; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
