#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
python /tests/verify_static.py

if [[ ! -f /logs/verifier/reward.txt ]]; then
    printf '0\n' > /logs/verifier/reward.txt
fi
