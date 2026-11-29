#!/bin/sh
set -eu
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
chmod -R go-rwx /tests
if [ -d /solution ]; then chmod -R go-rwx /solution; fi
python3 /tests/test_outputs.py
