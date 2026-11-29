#!/bin/bash
mkdir -p /logs/verifier
cd /tests
python3 /tests/verify.py
echo "exit code $?"
if [ ! -s /logs/verifier/reward.txt ]; then echo 0 > /logs/verifier/reward.txt; fi
