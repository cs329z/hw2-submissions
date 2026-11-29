# Fix the month-end bank reconciliation script

Our finance team reconciles the general ledger against the bank statement every month. A
contractor automated it in `/app/reconcile.py`, which is run as

```
python3 /app/reconcile.py --ledger LEDGER.csv --bank BANK.csv --rates RATES.csv --holidays HOLIDAYS.txt --out OUT.json
```

Finance has found that its output does not agree with the reconciliations they did by hand,
and they no longer trust it. Please fix `/app/reconcile.py` so that it reproduces the team's
decisions.

- `/app/RULES.md` documents the input formats, the matching procedure and the output
  format. Three parts of the team's practice were never written down; they are marked
  **UNWRITTEN** there, and the contractor had to guess them.
- `/app/history/` has three months the team reconciled by hand (January–March 2026): each
  folder holds that month's input files and the signed-off answer,
  `signed_off_matches.json`. The team applied one consistent practice in all three months;
  where the script, the contractor's guesses and the team's answers disagree, the written
  rules and the team's answers are right.
- The script will be run on other months' exports, which have different dates, bank
  holidays, exchange rates and transactions, so it has to implement the practice in
  general, not just reproduce these three answers.
- It will also be used for our high-volume operating account, whose monthly exports have
  up to about 50,000 ledger entries and 60,000 bank rows. On files of that size the script
  must finish in under 60 seconds on a single CPU core.
- Keep the same command-line interface and use only the Python standard library
  (Python 3.12 is installed).
