#!/bin/bash
# Start a Spark standalone cluster inside this container: 1 master + 2 workers
# (1 core / 2 GB each -> one 1-core, 1 GB executor per worker, 2 cores in total).
# Idempotent: only starts what is not already running.
SPARK_HOME="${SPARK_HOME:-/opt/spark}"
LOG_DIR=/var/log/spark
mkdir -p "$LOG_DIR" /tmp/spark-events

# Prints the number of alive workers, or -1 if the master is not reachable.
alive_workers() {
  python3 - <<'PY'
import json, urllib.request
try:
    with urllib.request.urlopen("http://localhost:8080/json/", timeout=3) as r:
        print(json.load(r).get("aliveworkers", 0))
except Exception:
    print(-1)
PY
}

if [ "$(alive_workers)" = "-1" ]; then
  nohup "$SPARK_HOME/bin/spark-class" org.apache.spark.deploy.master.Master \
    --host localhost --port 7077 --webui-port 8080 > "$LOG_DIR/master.log" 2>&1 &
  for _ in $(seq 1 60); do
    [ "$(alive_workers)" != "-1" ] && break
    sleep 1
  done
fi

n=$(alive_workers)
if [ "$n" = "-1" ]; then
  echo "Spark master failed to start, see $LOG_DIR/master.log" >&2
  exit 1
fi

i=$n
while [ "$i" -lt 2 ]; do
  i=$((i + 1))
  SPARK_WORKER_DIR="/tmp/spark-worker-$i" nohup "$SPARK_HOME/bin/spark-class" \
    org.apache.spark.deploy.worker.Worker spark://localhost:7077 \
    --host localhost --cores 1 --memory 2g --webui-port "808$i" \
    > "$LOG_DIR/worker-$i-$$.log" 2>&1 &
done

for _ in $(seq 1 60); do
  if [ "$(alive_workers)" -ge 2 ]; then
    echo "Spark cluster is up: spark://localhost:7077 with 2 workers"
    exit 0
  fi
  sleep 1
done
echo "Spark workers failed to register, see $LOG_DIR" >&2
exit 1
