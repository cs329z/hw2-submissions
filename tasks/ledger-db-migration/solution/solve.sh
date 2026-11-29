#!/bin/bash
# Oracle: install the reference migration as /app/migrate.py.
set -euo pipefail

cp /solution/migrate.py /app/migrate.py
python3 /app/migrate.py /app/data/ledgerly_v1.db /tmp/oracle_check_v2.db
rm -f /tmp/oracle_check_v2.db
