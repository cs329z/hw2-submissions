#!/bin/bash
set -euo pipefail

# The oracle installs the reference Python port shipped alongside this script.
cp "$(dirname "$0")/billcalc.py" /app/billcalc.py
