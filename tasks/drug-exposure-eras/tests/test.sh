#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
if ! python /tests/test_outputs.py; then
  echo "Verifier crashed; assigning reward 0"
  echo 0 > /logs/verifier/reward.txt
fi
