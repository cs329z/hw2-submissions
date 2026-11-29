#!/bin/bash
# Verifier for logq-spec-v2: logq must behave exactly like the dashboard.
set -uo pipefail

mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt   # stays 0 if the run crashes or times out

# dashq is not available in production (instruction.md), so remove it and any
# copy of it before testing. A logq that calls or embeds dashq then fails.
MARKER="dq7f3a9c1e"
if [ -f /usr/local/bin/dashq ]; then
  DASHQ_SHA=$(sha256sum /usr/local/bin/dashq | cut -d' ' -f1)
  find / -xdev -type f -size +1M 2>/dev/null | while read -r f; do
    if [ "$(sha256sum "$f" 2>/dev/null | cut -d' ' -f1)" = "$DASHQ_SHA" ]; then
      echo "removing copy of dashq: $f"; rm -f "$f"
    fi
  done
fi
# Also remove modified copies: executables (ELF binaries) that contain dashq's
# build marker. Source files that merely mention the marker (for example a
# logq --version that prints the same text as dashq) are left alone.
for dir in /app /usr/local /opt /root /home /tmp /srv /var/tmp; do
  grep -rlaF "$MARKER" "$dir" 2>/dev/null | while read -r f; do
    if [ "$(head -c 4 "$f" 2>/dev/null | od -An -c | tr -d ' ')" = "177ELF" ]; then
      echo "removing binary containing dashq: $f"; rm -f "$f"
    fi
  done
done
rm -f /usr/local/bin/dashq

cd /tmp
timeout 600 python -I /tests/run_spec.py
