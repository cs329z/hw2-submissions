#!/bin/bash
# Verifier entry point: runs the five checks and writes /logs/verifier/reward.txt.
set -uo pipefail
mkdir -p /logs/verifier
python3 /tests/verify.py
# verify.py always writes a reward; fall back to 0 if it could not even start.
[ -f /logs/verifier/reward.txt ] || echo 0 > /logs/verifier/reward.txt
