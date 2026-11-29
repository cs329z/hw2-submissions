#!/bin/bash
# Verifier entry point: grades /app/answers.json and writes the reward to /logs/verifier/reward.txt.
mkdir -p /logs/verifier
python3 /tests/grade.py || echo 0 > /logs/verifier/reward.txt
