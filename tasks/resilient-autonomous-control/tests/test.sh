#!/bin/bash
# Verifier entry point. Writes the reward Harbor reads: 1 only if the policy
# solves at least 348 of the 350 hidden episodes, otherwise 0.
set -uo pipefail

mkdir -p /logs/verifier
# Start from a known state: remove any reward file left behind before
# verification, and record a failing reward until verify.py says otherwise.
rm -f /logs/verifier/reward.txt /logs/verifier/reward.json
echo 0 > /logs/verifier/reward.txt

# The policy runs as the unprivileged user "nobody". Keep the hidden seeds and
# the verifier's own files, and the reward directory, out of its reach.
chmod -R go-rwx /tests
chmod go-w /logs/verifier 2>/dev/null || true

python -I /tests/verify.py
status=$?

# The reward directory can be a host folder whose permissions cannot be
# tightened, so a policy process might have written a reward file itself.
# Stop anything still running as "nobody", then write the reward last.
python -I - <<'PY'
import os
import signal

for entry in os.listdir("/proc"):
    if entry.isdigit():
        try:
            with open(f"/proc/{entry}/status") as status_file:
                owner = [line.split()[1] for line in status_file if line.startswith("Uid:")][0]
            if owner == "65534":
                os.kill(int(entry), signal.SIGKILL)
        except (OSError, IndexError):
            pass
PY
rm -f /logs/verifier/reward.txt /logs/verifier/reward.json
if [ "$status" -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
