# Close output format

`python -m close.run --month YYYY-MM --data DATA_DIR --out OUT_DIR` writes exactly these two files into `OUT_DIR` (creating the
directory if needed) and exits with status 0. For exports of any size allowed in `data_dictionary.md`, a close for one
month must finish within 3 minutes and use at most 2 GiB of address space (the limit `ulimit -v` sets), on one CPU.

## `revenue_YYYY-MM.csv`
- Header: `product_line,region,recognized_usd_cents`.
- 12 data rows: every product line in the order `core`, `addon`, `services`, and within each, every region in the order `NA`,
  `EU`, `JP`, `ME`. A pair with no activity has the value `0`.
- `recognized_usd_cents` is an integer number of US cents (policy 8.1). It may be negative.

## `deferred_YYYY-MM.csv`
- Header: `product_line,opening_usd_cents,billings_usd_cents,recognized_usd_cents,refunds_usd_cents,credits_usd_cents,closing_usd_cents`.
- 3 data rows, in the order `core`, `addon`, `services` (policy 8.2).
- Integer US cents. `closing = opening + billings − recognized − refunds − credits` holds on every row.

Both files are comma-separated, with `\n` line endings, no quoting, no index column and no extra columns. A final newline is
optional.
