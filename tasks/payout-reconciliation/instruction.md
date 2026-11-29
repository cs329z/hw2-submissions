Since we launched checkout in Europe and Japan, our morning payout reconciliation has been
reporting nonsense: almost every payout shows as a mismatch, and the order checks flag the wrong orders.

Please fix `/app/reconcile.py` so the report it writes is correct, as described in `/app/RUNBOOK.md`,
then run it on the data in `/app/data` to produce this morning's report at `/app/output/report.json`.
Every payout in this data that has a bank deposit should tie out once the script computes payouts the
way Paystream does.

The script runs every morning on that day's new files, as
`python3 /app/reconcile.py --data-dir <dir> --out <file>`. Keep that command-line interface, and
make sure it works on any day's data, not just the files you have here.
