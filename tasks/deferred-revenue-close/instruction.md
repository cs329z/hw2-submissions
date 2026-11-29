Quillmoor's finance team closes each month with the Python package in `/app/close`, run as

    python -m close.run --month 2026-10 --data /app/data --out /app/out

For October 2026 its recognised revenue and deferred revenue totals do not agree with the general ledger in
`/app/ledger/2026-10.json`, and the controller no longer trusts any of its numbers.

Fix the pipeline so that, for any close month, both files it writes follow the revenue policy in `/app/docs/revenue_policy.md`
exactly, in the format given in `/app/docs/output_format.md`. The input files are described in `/app/docs/data_dictionary.md`.
Keep the command above working. The same command will be run for the November 2026 close and later months, on exports in the
same format at full production volume; the export sizes and the time and memory limits are in the docs.

Do not change anything under `/app/data`, `/app/ledger` or `/app/docs`.
