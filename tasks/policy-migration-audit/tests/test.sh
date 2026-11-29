#!/bin/bash
set -u
mkdir -p /logs/verifier
if python -I /tests/test_outputs.py; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
