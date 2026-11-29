#!/bin/bash
# Reference solution: submit the original program's own C source (the one
# true awk, release 20231127), with a build.sh that compiles it. bison is not
# installed, so the parser it generated from awkgram.y is included.
set -euo pipefail
mkdir -p /app/clean
cp -r /solution/awk-src/. /app/clean/
chmod +x /app/clean/build.sh
# Spot-check the build against the installed original while it still exists.
work=$(mktemp -d)
cp -r /app/clean/. "$work/"
(cd "$work" && bash build.sh >/dev/null 2>&1)
printf 'a b c\n1 2 3\n' > "$work/in"
diff <(awk '{ print NF, $2 * 2; n += $1 } END { printf "%.3f\n", n / 3 }' "$work/in") \
     <("$work/awk" '{ print NF, $2 * 2; n += $1 } END { printf "%.3f\n", n / 3 }' "$work/in")
echo "spot check passed"
