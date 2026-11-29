#!/bin/bash
# Verifier entry point: runs the agent's /app/controller.py on the hidden scenarios.
set -uo pipefail
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
python /tests/verify.py /app/controller.py
