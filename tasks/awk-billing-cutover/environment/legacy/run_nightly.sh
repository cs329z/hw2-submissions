#!/bin/bash
# run_nightly.sh -- Harbor Valley Water nightly cycle-billing batch
export LC_ALL=C TZ=America/Los_Angeles
#
# usage: run_nightly.sh <in_dir> <out_dir>
#
#   <in_dir>  holds tonight's extracts: run.txt accounts.psv reads.psv
#             rates.psv adjustments.psv holds.psv  (see DATA_DICTIONARY.md)
#   <out_dir> receives bills.psv statements.txt late_notices.psv
#             exceptions.psv route_summary.psv run_log.txt
#
# Steps communicate through files in a private work directory that is removed
# on exit.  Any step that fails aborts the run (set -e); operations re-run the
# whole night after fixing the input.
#
# 2004-03-02 rkl  first version, replaces cyc_bill.sh on the HP-UX box
# 2009-07-21 dmt  moved to gawk; step numbering 10..80
# 2013-02-11 dmt  late notices split out of statements (step 50)
# 2018-10-30 jpw  RHEL 7 migration: pin LC_ALL/TZ, the print vendor diffs
#                 our files byte for byte against the previous run
set -eu

if [ $# -ne 2 ]; then
    echo "usage: $0 <in_dir> <out_dir>" >&2
    exit 2
fi
IN=$1
OUT=$2
BIN=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT"
WORK=$(mktemp -d "${TMPDIR:-/tmp}/hvw_nightly.XXXXXX")
trap 'rm -rf "$WORK"' EXIT

RUN_DATE=$(gawk -F= '$1 == "run_date" { print $2 }' "$IN/run.txt")
BATCH=$(gawk -F= '$1 == "batch" { print $2 }' "$IN/run.txt")
CYCLE=$(gawk -F= '$1 == "cycle" { print $2 }' "$IN/run.txt")

for s in 10 20 30 40 50 60; do : > "$WORK/exc.$s"; done
: > "$WORK/stats"

V="-v run_date=$RUN_DATE -v batch=$BATCH -v cycle=$CYCLE -v STATS=$WORK/stats"

# 10  validate reads, compute consumption
gawk $V -v EXC="$WORK/exc.10" -f "$BIN/10_reads.awk" \
    "$IN/reads.psv" > "$WORK/reads.ok"

# 20  attach account master data
gawk $V -v EXC="$WORK/exc.20" -f "$BIN/20_accounts.awk" \
    "$IN/accounts.psv" "$WORK/reads.ok" > "$WORK/joined"

# 30  price consumption
gawk $V -v EXC="$WORK/exc.30" -f "$BIN/30_rate.awk" \
    "$IN/rates.psv" "$WORK/joined" > "$WORK/rated"

# 40  post adjustment memos
gawk $V -v EXC="$WORK/exc.40" -f "$BIN/40_adjust.awk" \
    "$WORK/rated" "$IN/adjustments.psv" > "$WORK/adj"

# 50  balance-forward aging and late notices
gawk $V -v EXC="$WORK/exc.50" -v LATE="$OUT/late_notices.psv" \
    -f "$BIN/50_due.awk" "$IN/holds.psv" "$IN/accounts.psv" > "$WORK/aging"

# 60  bills and printed statements
gawk $V -v EXC="$WORK/exc.60" -v BILLS="$OUT/bills.psv" \
    -v STMT="$OUT/statements.txt" -f "$BIN/60_statements.awk" \
    "$WORK/aging" "$WORK/adj" "$WORK/rated"

# 70  route summary for the field-operations dashboard
gawk $V -f "$BIN/70_summary.awk" \
    "$OUT/bills.psv" "$WORK/aging" "$OUT/late_notices.psv" \
    > "$OUT/route_summary.psv"

# 80  exceptions file and control totals
gawk $V -v EXCOUT="$OUT/exceptions.psv" -f "$BIN/80_runlog.awk" \
    "$WORK/exc.10" "$WORK/exc.20" "$WORK/exc.30" "$WORK/exc.40" \
    "$WORK/exc.50" "$WORK/exc.60" "$WORK/stats" "$OUT/bills.psv" \
    > "$OUT/run_log.txt"
