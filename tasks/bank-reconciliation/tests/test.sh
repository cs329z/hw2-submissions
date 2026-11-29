#!/bin/bash
# Verifier entry point: grade.py writes /logs/verifier/reward.txt (a float in [0, 1]).
mkdir -p /logs/verifier
python3 /tests/grade.py
if [ ! -s /logs/verifier/reward.txt ]; then
  echo "grader crashed; reward 0"
  echo 0 > /logs/verifier/reward.txt
fi
