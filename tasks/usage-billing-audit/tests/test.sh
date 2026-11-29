#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
# The replacement must not depend on the legacy engine: remove every copy of it.
rm -f /usr/local/bin/legacy-billing
find / -xdev \( -name 'legacy_billing*' -o -name 'legacy-billing' \) \
  -not -path '/proc/*' -not -path '/tests/*' -exec rm -rf {} + 2>/dev/null

if python /tests/test_outputs.py; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
