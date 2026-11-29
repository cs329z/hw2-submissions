#!/bin/bash
set -euo pipefail

mkdir -p /app/tests
cp "$(dirname "$0")/test_conformance.py" /app/tests/test_conformance.py
