#!/bin/sh
set -eu
cp /solution/recall.py /solution/labels.py /solution/inspection.py /solution/custody.py /solution/quality.py /app/
python /app/recall.py /app/incident /app/pull-list.json
