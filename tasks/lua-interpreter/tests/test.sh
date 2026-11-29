#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
# Default to 0 so that a crash or timeout in the verifier never yields credit.
echo 0 > /logs/verifier/reward.txt

python /tests/verify.py
