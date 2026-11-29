#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
gcc -O2 -D_GNU_SOURCE -Isrc -o executable src/ministat.c -lm
