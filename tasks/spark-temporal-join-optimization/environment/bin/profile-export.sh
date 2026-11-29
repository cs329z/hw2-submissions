#!/bin/bash
# Keep the Spark application alive across short agent tool calls.
set -eu
case "${1:-}" in
  baseline|candidate) ;;
  *) echo "usage: profile-export.sh baseline|candidate" >&2; exit 2 ;;
esac
run=$(mktemp -d "/tmp/export-$1.XXXXXX")
mkdir "$run/events"
cp /app/jobs/export_ship_from_mismatches.py "$run/export_ship_from_mismatches.py"
(
    publish_profile() {
        local artifacts=/logs/artifacts
        [[ -d "$artifacts" && -w "$artifacts" ]] || return 0
        local destination="$artifacts/spark-profiles/${run##*/}"
        mkdir -p "$destination"
        cp "$run/summary" "$destination/summary.txt"
        if [[ -f "$run/plan.txt" ]]; then
            cp "$run/plan.txt" "$destination/"
        fi
    }
    trap publish_profile EXIT

    start=$SECONDS
    # export-summary.py reads a single uncompressed JSON event log.
    if spark-submit --conf "spark.eventLog.dir=file://$run/events" \
        --conf spark.eventLog.rolling.enabled=false --conf spark.eventLog.compress=false \
        "$run/export_ship_from_mismatches.py" > "$run/spark.log" 2>&1; then
        echo "Export wall time: $((SECONDS-start)) seconds"
        python3 /app/bin/export-summary.py "$run" "$1"
    else
        tail -30 "$run/spark.log" >&2
        exit 1
    fi
) </dev/null > "$run/summary" 2>&1 &
echo "Started $1. Read $run/summary when ready; full log: $run/spark.log"
