#!/bin/bash
set -euo pipefail
mkdir -p /app/trader_assets
g++ -O3 -std=c++17 /solution/generate.cpp -o /tmp/coin-policy-generator
/tmp/coin-policy-generator > /app/trader_assets/policy.json
cp /solution/policy.py /app/trader_assets/policy.py
cp /solution/trader.py /app/trader.py
