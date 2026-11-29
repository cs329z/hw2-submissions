#!/bin/bash
# Reference solution: install the backtester, then run the search protocol with it.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
cp "$HERE/backtest.py" /app/backtest.py
python "$HERE/search.py"
