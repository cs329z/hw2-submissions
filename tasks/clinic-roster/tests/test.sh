#!/bin/bash
# Runs as root in the separate verifier container. Write 0 first so that any
# crash, kill, or timeout still leaves a valid reward.
mkdir -p /logs/verifier
chown root:root /logs/verifier
chmod 755 /logs/verifier
echo 0 > /logs/verifier/reward.txt
rm -rf /logs/artifacts  # only /app/roster.py may reach grading
/usr/local/bin/python3 -I -S /tests/verify.py
