#!/bin/bash
# Uses its own master copies of runner.js and normalize.js so edits to the
# agent-visible copies in /app cannot change grading.
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
python3 /tests/grade.py
