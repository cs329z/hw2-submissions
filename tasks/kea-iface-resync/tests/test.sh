#!/bin/bash
# Verifier entry point. Rebuilds Kea from the (possibly modified) source tree,
# then runs black-box scenarios against kea-dhcp4 using real network interfaces.
set -uo pipefail
mkdir -p /logs/verifier
cd /opt/kea
if ! ( meson compile -C build -j 4 && meson install -C build && ldconfig ) > /logs/verifier/build.log 2>&1; then
    echo "Kea failed to build from the modified sources (see build.log)."
    tail -n 40 /logs/verifier/build.log
    echo 0 > /logs/verifier/reward.txt
    exit 0
fi
python3 /tests/test_outputs.py 2>&1 | tee /logs/verifier/test-stdout.txt
if [ ! -f /logs/verifier/reward.txt ]; then
    echo 0 > /logs/verifier/reward.txt
fi
