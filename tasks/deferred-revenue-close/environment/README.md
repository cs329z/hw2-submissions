# Quillmoor month-end close

The close turns the payment processor's webhook export into two files the controller signs off each month: recognised revenue
by product line and region, and the deferred revenue rollforward by product line.

    python -m close.run --month 2026-10 --data /app/data --out /app/out

| Path | Contents |
|---|---|
| `close/` | The close pipeline (Python 3.12, standard library only) |
| `data/` | Exports for the October 2026 close: `events.jsonl`, `invoices.csv`, `catalog.csv`, `fx_rates.csv` |
| `ledger/2026-10.json` | General ledger control totals for October 2026 |
| `docs/revenue_policy.md` | The revenue recognition policy (the source of truth for every number) |
| `docs/data_dictionary.md` | Input file formats |
| `docs/output_format.md` | Output file formats |
