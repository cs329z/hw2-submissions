# billing

Generates monthly usage invoices for Lumen Cloud. Python 3.12, standard library only.

## Run

    python -m billing.run --data-dir data --month 2026-10 --out invoices/2026-10.json

`--data-dir` is any directory with `events.csv`, `customers.json`,
`pricing.json`, and `credits.json` in the format described in
`DATA_FORMAT.md`. `--month` is `YYYY-MM`.

This package is a replacement for the legacy billing engine,
`legacy-billing`, which takes the same arguments and writes the same output
format.

## Output format

    {
      "month": "2026-10",
      "invoices": [
        {
          "customer_id": "C001",
          "plan": "pro",
          "lines": [
            {"item": "api_calls", "quantity": "60000", "amount_cents": 400},
            {"item": "storage_gb_hours", "quantity": "12.50", "amount_cents": 16},
            {"item": "minimum_commit", "quantity": "1", "amount_cents": 4584},
            {"item": "credits", "quantity": "1", "amount_cents": -1500}
          ],
          "subtotal_cents": 3500,
          "tax_cents": 0,
          "total_cents": 3500
        }
      ]
    }

- `invoices` is sorted by `customer_id`. Sub-accounts have no invoice of their own.
- `lines` holds one line per metric with a nonzero billable quantity
  (`api_calls`, then `storage_gb_hours`), then `minimum_commit` if it applies,
  then `credits` if any credit was used.
  `quantity` is the billable quantity as a decimal string. All amounts are
  integer cents.

## Tests

    python -m unittest discover -s tests
