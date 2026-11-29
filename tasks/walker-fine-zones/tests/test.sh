#!/bin/sh
set -u
mkdir -p /logs/verifier
printf '0\n' > /logs/verifier/reward.txt
if [ -f /app/recover.py ] && python /tests/verify.py /app /logs/verifier/details.json; then
    printf '1\n' > /logs/verifier/reward.txt
fi
