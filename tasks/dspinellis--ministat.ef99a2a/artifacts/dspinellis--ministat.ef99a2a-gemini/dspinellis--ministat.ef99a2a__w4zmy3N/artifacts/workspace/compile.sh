#!/bin/sh
set -e
gcc -O2 -Wall -Wextra ministat.c -lm -o executable
