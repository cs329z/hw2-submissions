#!/bin/bash
# Verifier entry point: reward 1 only if migrate.py reproduces the reference
# v2 database exactly on the snapshot seed, on two unseen seeds and at production size.
set -uo pipefail

mkdir -p /logs/verifier
if python3 /tests/test_outputs.py; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
