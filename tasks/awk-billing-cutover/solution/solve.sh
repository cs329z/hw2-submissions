#!/bin/bash
# Oracle: install the reference Python port of the legacy batch and check it on the sample night.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p /app/port
cp "$here/nightly.py" /app/port/nightly.py

out="$(mktemp -d)"
python3 /app/port/nightly.py /app/samples/2026-06-14/in "$out/night"
diff -r /app/samples/2026-06-14/out "$out/night"
echo "sample night identical"
