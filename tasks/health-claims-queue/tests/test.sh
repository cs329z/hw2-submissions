#!/bin/bash
# Verifier entry point: score the final claims database against the expected decisions.
set -uo pipefail

mkdir -p /logs/verifier
if ! python3 /tests/test_outputs.py; then
  echo 0 > /logs/verifier/reward.txt
fi
