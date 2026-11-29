# Fix the monthly revenue report

Finance uses the Python pipeline in `/app/ledger` to turn exports from Payflow,
our payment processor, into a monthly revenue report:

```
cd /app && python -m ledger --events <events.jsonl> --rates <rates.csv> --output <report.json>
```

Accounting reconciled the March 2026 export by hand, and our report doesn't
match theirs. The export, the FX rates file, and accounting's report are in
`/app/data/2026-03/`. Accounting's report is what the pipeline should have
produced for those inputs. The unit tests in `/app/tests` all pass, so they
haven't caught the problem.

`/app/SPEC.md` defines how the report must be computed. Payflow's
documentation for its events is in `/app/docs/`. Fix the pipeline so it
follows the spec for **any** valid export and rates file, not just March's.
When you're done, it will be run on other exports, including other months and
a full quarter. Those exports exercise every rule in the spec, including
situations that don't occur in the March sample.

Keep the command-line interface and the output format unchanged.
