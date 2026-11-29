#!/bin/bash
set -uo pipefail

# Hidden sheets and expected outputs live in /tests/cases (uploaded only after the agent finished).
if python /tests/test_outputs.py /app/sheet.py /tests/cases; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
