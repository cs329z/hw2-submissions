#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
/usr/local/bin/python3 -I /tests/verify.py || echo 0 > /logs/verifier/reward.txt
