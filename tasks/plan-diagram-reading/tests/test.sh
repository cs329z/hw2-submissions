#!/bin/bash
# Verifier entry point: compares /app/output/prerequisites.csv with the arrows
# the diagram was drawn from and writes the reward (1 = all rows correct).
set -uo pipefail

mkdir -p /logs/verifier
if python /tests/test_outputs.py; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
