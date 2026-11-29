#!/bin/bash
# Runs /app/extract.py on each hidden filing (no network, unprivileged user) and scores it.
set -uo pipefail
mkdir -p /logs/verifier
python3 /tests/grade.py
