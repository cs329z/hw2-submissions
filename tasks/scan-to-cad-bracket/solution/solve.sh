#!/bin/bash
# Oracle: measure every parameter from the scan (no hidden information), then
# install the parametric FreeCAD build script.
set -euo pipefail
python3 -B /solution/measure_scan.py /app/scan/bracket.stl /app/params.json
cp /solution/make_bracket.py /app/make_bracket.py
python3 /app/make_bracket.py /app/params.json /app/bracket.step
echo "oracle done: /app/params.json, /app/make_bracket.py, /app/bracket.step"
