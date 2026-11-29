#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
python /tests/verify.py --app /app --output /logs/verifier
exit 0
