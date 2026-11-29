#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
printf '0\n' > /logs/verifier/reward.txt
python /tests/verify.py
# verify.py owns the reward and diagnostics; a rejected candidate is a completed check.
exit 0
