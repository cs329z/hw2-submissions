#!/bin/bash
# Verifier entry point. verify.py writes /logs/verifier/reward.txt (0 or 1) and details.json.
set -uo pipefail

mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
python /tests/verify.py
