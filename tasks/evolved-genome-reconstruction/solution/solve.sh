#!/bin/bash
# Oracle: install the reference reconstruction tool (it never sees the hidden lines' answers).
set -euo pipefail

mkdir -p /app/tool
cp /solution/reconstruct.py /app/tool/reconstruct.py
