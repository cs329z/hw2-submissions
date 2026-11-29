#!/bin/bash
# Fly /app/controller.py on the hidden scenarios with a clean simulator copy.
# -I -S: ignore environment variables, user site-packages and .pth files, so
# nothing the agent installed can change how the verifier itself runs.
mkdir -p /logs/verifier
python3 -I -S /tests/verify.py
if [ ! -s /logs/verifier/reward.txt ]; then
  echo 0 > /logs/verifier/reward.txt
fi
