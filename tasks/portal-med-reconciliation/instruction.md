You are helping a primary-care clinic keep a patient's chart up to date.
Today is 2026-11-20.

The patient, Maria D. (67), has sent the clinic ten patient-portal messages
since her last visit. They are in `/app/inbox/`, one file per message, each
with a date. Her chart is the SQLite database `/app/chart.db`, which also
holds her pharmacy's prescription fill history (read-only reference data).

Your job: read every message, check them against the fill history, and update
the chart so that it correctly reflects her current situation, following the
clinic's reconciliation policy in `/app/policy.md` exactly. The chart has
four parts: medications, allergies (including intolerances), problems, and
safety flags.

Resources:

- `/app/policy.md`: the rules you must follow. Read it first.
- `/app/formulary.csv`: generic names, brand names, common nicknames, drug
  classes, and tablet strengths.
- `/app/otc_products.csv`: the ingredients of combination over-the-counter
  products.
- `ehr`: a command-line tool for viewing and editing the chart. Run
  `ehr --help` and `ehr <command> --help` for usage. For example,
  `ehr list meds` shows the current medications with their row ids,
  `ehr fills` shows the pharmacy fill history, and `ehr lookup "<name>"`
  searches the formulary and OTC products. You may also edit `/app/chart.db`
  directly with Python's `sqlite3` module if you prefer.

Do not delete rows from the chart, except to remove something you yourself
entered in error (policy rule 11); the policy explains how to record stopped
medicines and disproven allergies. Do not modify the fill history. When you
are finished, the chart in `/app/chart.db` is graded as it stands, so check
it before you finish.
