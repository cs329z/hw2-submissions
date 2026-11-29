#!/bin/bash
# Oracle: install the reference extractor (a rule-based HTML table parser).
set -euo pipefail
cp "$(dirname "$0")/extract.py" /app/extract.py
python3 /app/extract.py /app/filings/filing_01.htm
