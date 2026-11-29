# Make logq behave exactly like the dashboard

`logq`, in `/app`, is the command-line and Python log filter our on-call
engineers use. It implements version 1 of the filter language
(`/app/docs/spec-v1.md`). The Observability dashboard's query bar, a
TypeScript app, implements version 2. Because the two differ, saved queries
return different results in each: last week a `status >= 500` alert query
silently missed records that some services log with `"status": "503"` as a
string.

Update `logq` so that it gives **exactly the same results as the dashboard**
for every query, record and command line, including which queries are
rejected, the column reported for each error, and the exact output text.

In effect, `logq` becomes a Python port of the dashboard's TypeScript
engine. Wherever Python and its standard library would behave differently
from the dashboard, the dashboard's behavior is what counts.

- `/app/docs/spec-v2.md` is the dashboard team's draft of version 2. What it
  states is correct, but it does not cover every detail, and where it is
  silent the dashboard's behavior is the definition. `/app/CHANGELOG.md`
  summarizes how v2 differs from v1, including two new command-line options,
  `--fields` and `--sort`.
- `dashq` (on the `PATH`) is the dashboard's query engine built as a
  command-line tool. It takes the same arguments as the `logq` command line
  (spec section 6). Use it to find out what the dashboard does.
- `dashq` is a development aid only: it is not installed where `logq` runs in
  production. `logq` must not run, copy or embed `dashq`. It is removed
  before your work is checked.
- Both interfaces must match the dashboard: the Python API
  (`logq.compile(query)`, `Filter.matches(record)`,
  `logq.matches(query, record)`, `logq.QueryError` and its `column`) and the
  command line (`logq ...` or `python -m logq ...`), compared by exit status
  and exact standard output. Keep the package at `/app/logq` with these public
  names; you may restructure the code inside it.
- The tests in `/app/tests` were written for v1, so some of them describe
  behavior that v2 changes. Update them as you see fit; they are not used for
  grading.

Your work will be checked by comparing `logq` with the dashboard on many
queries, records and command lines, covering every section of the spec.
