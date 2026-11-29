# Automate the month-end bank reconciliation

You are helping the controller of Northwind Outdoor Co. automate the monthly bank
reconciliation of the company's operating account. Today it is done by hand in a
spreadsheet; the controller wants a program that produces the reconciliation
directly from the raw bank and general-ledger exports.

Everything you need is in `/app`:

* `/app/docs/reconciliation_policy.md` — the company's reconciliation rules and the exact
  output format. **Follow it precisely.**
* `/app/docs/bank_export_format.md` — how the bank's CSV export is laid out.
* `/app/docs/bank_holidays.csv` — the bank's holiday calendar referenced by the policy.
* `/app/data/2026-10/` — October 2026, the month to reconcile now.
* `/app/data/2026-07/` — July 2026, an earlier month's inputs (same formats), which you can
  also use to try out your program.

## What to deliver

1. **`/app/reconcile.py`** — a Python 3 program run as

   ```
   python3 /app/reconcile.py <month_dir> <output_json>
   ```

   where `<month_dir>` is a month directory laid out like `/app/data/2026-10/` (its name is
   the period, e.g. `2026-10`). It must read that month's inputs and write the month's
   reconciliation to `<output_json>` as the JSON object described in section 5 of the policy.

2. **`/app/output/2026-10.json`** — October's reconciliation, produced by your program.

The controller will run your program on **other months** as well, with different
transactions, a different number of bank export pages, and different dates, all following
the same formats and policy. It must therefore implement the policy itself rather than rely
on anything specific to the months provided here. A run on one month should finish within
a minute. The Python standard library is sufficient; nothing needs to be installed.
