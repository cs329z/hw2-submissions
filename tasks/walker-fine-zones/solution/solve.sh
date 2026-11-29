#!/bin/sh
set -eu
cp /solution/recover.py /app/recover.py
cd /app && python recover.py
