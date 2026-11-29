#!/bin/sh
set -eu

cp "$(dirname "$0")/reference.py" /app/audit.py
cp "$(dirname "$0")/bridges.py" /app/bridges.py
