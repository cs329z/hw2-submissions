#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
python3 /tests/grade.py

# grade.py writes the reward itself; this is a backstop so that a crash before
# the file is written still produces a well-formed reward of 0.
if [ ! -s /logs/verifier/reward.txt ]; then
  echo 0 > /logs/verifier/reward.txt
fi
