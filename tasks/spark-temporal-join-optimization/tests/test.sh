#!/bin/bash
set -eu
logs=/logs/verifier
mkdir -p "$logs"
echo 0 > "$logs/reward.txt"
tests=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d /tmp/ship-from-verifier.XXXXXX)
job=/app/jobs/export_ship_from_mismatches.py
export TZ=UTC

stop_leftover_work() {
    # The Docker trial has its own PID namespace. Preserve init and the
    # verifier's caller chain even when a caller is a Python process.
    local keep=" 1 " pid=$$ stat proc name
    while (( pid > 1 )); do
        keep+="$pid "
        IFS= read -r stat < "/proc/$pid/stat"
        # The parent PID follows the state after the parenthesized name.
        read -r _ pid _ <<< "${stat##*) }"
    done

    for proc in /proc/[0-9]*; do
        pid=${proc##*/}
        case "$keep" in *" $pid "*) continue ;; esac
        IFS= read -r name 2>/dev/null < "$proc/comm" || continue
        case "$name" in
            java|python|python[0-9]*|mini-swe-agent|spark-submit|spark-class)
                kill -KILL "$pid" 2>/dev/null || true
                ;;
        esac
    done
    sleep 2
}

measure_pair() {
    local attempt=$1
    local reference="$work/reference-$seed-$attempt"
    local start=$SECONDS ref_s
    EXPORT_OUT="$reference" spark-submit "$tests/reference_job.py" \
        > "$logs/reference-$seed-$attempt.log" 2>&1
    ref_s=$((SECONDS-start))
    python3 "$tests/compare.py" "$expected" "$reference"
    limit=$((ref_s + 6))
    if (( ref_s * 130 / 100 > limit )); then limit=$((ref_s * 130 / 100)); fi
    echo "$pattern (seed $seed), timing pair $attempt: reference ${ref_s}s, budget ${limit}s"
    start=$SECONDS
    # Allow slower jobs to finish so a failure can distinguish rows from runtime.
    if ! timeout -k 5 "$((limit * 4))" spark-submit "$job" > "$logs/job-$seed-$attempt.log" 2>&1; then
        echo "Submitted job failed or exceeded the diagnostic time budget"
        exit 0
    fi
    elapsed=$((SECONDS-start))
    echo "Submitted job: ${elapsed}s"
    if ! python3 "$tests/compare.py" "$expected" "$submitted"; then exit 0; fi
    # Start the next measurement with no CSV at the required output path.
    mv -- "$submitted" "$work/submitted-$seed-$attempt"
    timing_pass=0
    if (( elapsed <= limit )); then timing_pass=1; fi
}

stop_leftover_work
export SPARK_CONF_DIR="$work/spark-conf"
mkdir -p "$SPARK_CONF_DIR"
cp -- "$tests/spark-defaults.conf" "$SPARK_CONF_DIR/spark-defaults.conf"
/app/bin/start-cluster.sh
for scenario in snapshots:4242 rotating:7937; do
    pattern=${scenario%:*}
    seed=${scenario#*:}
    export DATA_DIR="$work/inputs-$seed"
    expected="$work/answers-$seed"
    submitted="$DATA_DIR/output/ship_from_mismatches"
    mkdir -p "$DATA_DIR"
    HISTORY_PATTERN=$pattern SEED=$seed EXPECTED_OUT="$expected" \
        spark-submit --conf spark.eventLog.enabled=false \
        "$tests/generate_data.py" > "$logs/generate-$seed.log" 2>&1

    measure_pair 1
    attempts=1
    passed=$timing_pass
    # JVM startup and host load can move a close result across the cutoff.
    # Repeat close passes and close misses so one noisy run cannot decide them.
    margin=$(((limit * 15 + 99) / 100))
    if (( margin < 3 )); then margin=3; fi
    if (( elapsed >= limit - margin && elapsed <= limit + margin )); then
        echo "Within ${margin}s of the first budget. Running two more paired measurements."
        attempts=3
        # Retime the reference with each submission to account for changing
        # host conditions, then use the majority of the three paired results.
        for attempt in 2 3; do
            measure_pair "$attempt"
            passed=$((passed + timing_pass))
        done
    fi
    if (( passed * 2 <= attempts )); then
        echo "Runtime exceeded budget ($passed/$attempts timing pairs met their limit)"
        exit 0
    fi
    echo "Runtime accepted ($passed/$attempts timing pairs met their limit)"
done
echo 1 > "$logs/reward.txt"
echo "Both datasets passed correctness and time checks"
