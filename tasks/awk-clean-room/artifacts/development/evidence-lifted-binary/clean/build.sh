#!/bin/bash
set -e
gcc -O2 -o awk awk_main.c awk_data.c awk_funcs.c -lm
