# Monthly bank reconciliation

You are helping the finance team at Cedar & Pine Outfitters, a small outdoor-gear
wholesaler, close its books for October 2026.

Write a Python script at `/app/reconcile.py` that reconciles the company's cash ledger
with its bank statement for one month. The team will run it every month as

    python3 /app/reconcile.py <month folder>

and it must write `<month folder>/reconciliation.json`.

October's files are in `/app/data/2026-10/`. `/app/POLICY.md` explains what each file
contains, the reconciliation rules, and the exact format of `reconciliation.json`.
Follow it exactly, together with the notices in `/app/docs/` that it refers to.

Your script will be checked on October and on other months whose folders have the same
layout and follow the same rules, so it must work from the files it is given rather
than from anything specific to October. The environment has Python 3.12 and its
standard library.
