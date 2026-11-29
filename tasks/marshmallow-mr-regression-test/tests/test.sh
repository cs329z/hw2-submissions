#!/bin/bash
# Verifier entry point. grade.py writes the reward; if it crashes before doing
# so, record 0 so a broken run never counts as a success.
set -uo pipefail

mkdir -p /logs/verifier
if ! python3 /tests/grade.py; then
  echo "grade.py exited with an error"
  echo 0 > /logs/verifier/reward.txt
fi
if [ ! -s /logs/verifier/reward.txt ]; then
  echo 0 > /logs/verifier/reward.txt
fi
