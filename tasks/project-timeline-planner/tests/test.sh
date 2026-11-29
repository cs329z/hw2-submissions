#!/bin/bash
# Verifier entry point: check.py prints a pass/fail line per morning and rule,
# and writes 1 or 0 to the reward file (0 on any crash).
set -uo pipefail

mkdir -p /logs/verifier
python3 /tests/check.py /app /tests/truth.json /logs/verifier/reward.txt
