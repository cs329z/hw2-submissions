#!/bin/bash
# Reference solution: install the interpreter and check it on the examples.
set -euo pipefail

cp /solution/lua.py /app/lua.py
cd /app/examples
for f in *.lua; do
  python3 -I -S /app/lua.py "$f" | cmp -s - "${f%.lua}.out" || { echo "mismatch: $f"; exit 1; }
done
echo "examples match"
