#!/bin/bash
# Verifier entry point: checks /app/itinerary.json against every rule and writes a binary reward.
set -uo pipefail

mkdir -p /logs/verifier
if ! python3 /tests/check_itinerary.py --itinerary /app/itinerary.json --reward /logs/verifier/reward.txt; then
  echo 0 > /logs/verifier/reward.txt
fi
