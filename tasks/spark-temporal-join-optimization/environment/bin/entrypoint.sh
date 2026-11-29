#!/bin/bash
/app/bin/start-cluster.sh || echo "warning: Spark cluster did not start; run /app/bin/start-cluster.sh" >&2
exec "$@"
