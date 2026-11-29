#!/usr/bin/env bash
set -euo pipefail
chmod 755 /logs/verifier
printf '0\n' > /logs/verifier/reward.txt
python3 /tests/check_recovery.py /app/recover.py
printf '1\n' > /logs/verifier/reward.txt
