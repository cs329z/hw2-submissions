#!/bin/bash
# Verifier entry point. Harbor uploads tests/ to /tests after the agent finishes.
set -uo pipefail
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt   # default if anything below fails hard

python /tests/verify.py
