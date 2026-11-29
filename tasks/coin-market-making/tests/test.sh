#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
printf '0\n' > /logs/verifier/reward.txt
python /tests/test_outputs.py --submission /app/trader.py --rewards /logs/verifier
