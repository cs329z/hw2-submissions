#!/bin/bash
set -euo pipefail

cp /solution/port.py /app/port.py
# Sanity check against the legacy binary on the sample decks.
for deck in /app/legacy/decks/*.dat; do
  python /app/port.py < "$deck" | cmp - <(/app/legacy/gagred < "$deck")
done
