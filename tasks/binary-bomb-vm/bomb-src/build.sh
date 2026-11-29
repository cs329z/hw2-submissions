#!/bin/bash
# Rebuild the bomb binary from source and self-check it.
#   1. gen.py   -> bomb_data.h + answers.txt (oracle answers)
#   2. compile bomb.c (stripped, -O2) inside the same amd64 Ubuntu image the task uses
#   3. copy the binary to ../environment/bomb and ../tests/bomb_ref
#   4. check: oracle answers defuse all 6 phases; wrong answers for each phase explode;
#      phase-6 near-miss keys explode; the meet-in-the-middle reference solver recovers the phase-6 key
# Usage: ./build.sh   (needs docker and python3)
set -euo pipefail
cd "$(dirname "$0")"
IMAGE="ubuntu:24.04"

python3 gen.py
docker run --rm --platform linux/amd64 -v "$PWD":/src -w /src "$IMAGE" bash -c '
  set -e
  apt-get update -qq >/dev/null && apt-get install -y -qq gcc libc6-dev >/dev/null 2>&1
  gcc -O2 -s -static -fno-asynchronous-unwind-tables -o bomb bomb.c
  echo "== oracle answers"; ./bomb answers.txt
  echo "== wrong answer per phase (each must explode)"
  for k in 1 2 3 4 5 6; do
    head -n $((k - 1)) answers.txt > wrong.txt; echo "wrong" >> wrong.txt
    if ./bomb wrong.txt < /dev/null > out.txt; then echo "phase $k: DID NOT EXPLODE"; exit 1; fi
    grep -q "BOOM" out.txt && echo "phase $k: explodes on wrong input (ok)"
  done
  echo "== empty answers file"; : > empty.txt; ./bomb empty.txt < /dev/null || true
  echo "== phase 5 near-miss answers (each must explode)"
  while IFS= read -r key; do
    head -n 4 answers.txt > k.txt; printf "%s\n" "$key" >> k.txt
    if ./bomb k.txt < /dev/null > out.txt; then echo "answer $key: ACCEPTED (bad)"; exit 1; else echo "answer $key: rejected (ok)"; fi
  done < near_misses5.txt
  echo "== phase 6 near-miss keys (each must explode)"
  while IFS= read -r key; do
    head -n 5 answers.txt > k.txt; printf "%s\n" "$key" >> k.txt
    if ./bomb k.txt < /dev/null > out.txt; then echo "key $key: ACCEPTED (bad)"; exit 1; else echo "key $key: rejected (ok)"; fi
  done < near_misses.txt
  echo "== reference meet-in-the-middle solver (proves phase 6 is solvable; under emulation on arm64 hosts)"
  gcc -O2 -o mitm_solver mitm_solver.c
  start=$(date +%s); key=$(./mitm_solver); end=$(date +%s)
  echo "solver found: $key in $((end - start)) s"
  [ "$key" = "$(sed -n 6p answers.txt)" ] || { echo "solver key differs from oracle key"; exit 1; }
  rm -f mitm_solver
  rm -f k.txt
  rm -f wrong.txt out.txt empty.txt
'
cp bomb ../environment/bomb
cp bomb ../tests/bomb_ref
rm bomb
echo "binary copied to environment/bomb and tests/bomb_ref"
