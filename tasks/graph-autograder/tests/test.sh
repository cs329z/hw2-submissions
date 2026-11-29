#!/bin/bash
# Verifier entry point: grades hidden and provided submissions with the repaired
# autograder in many orders and writes a binary reward (see verify.py).
set -u
mkdir -p /logs/verifier
python3 /tests/verify.py
if [ ! -s /logs/verifier/reward.txt ]; then
  echo 0 > /logs/verifier/reward.txt
fi
