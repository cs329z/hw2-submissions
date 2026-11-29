# Porting `legacy-billing`

`legacy-billing` computes our customers' monthly usage invoices. Its source
code was lost years ago; all we have is the compiled build installed at
`/usr/local/bin/legacy-billing`. We're retiring it, and its replacement has to
be a pure-Python port that produces **exactly** the same invoices.

```bash
legacy-billing invoice --data /app/data --customer acme --period 2026-11
```

prints one customer's invoice for one month as JSON. `/app/data` has a sample
dataset you can try it on, and you can point `--data` at any directory of
your own.

## Input files

A data directory holds three files:

- `customers.json`: a list of customers. Each has an `id`, an IANA `timezone`
  (e.g. `America/Los_Angeles`), a `plan` name, a `start_date` and an
  `end_date` (`YYYY-MM-DD` calendar dates in the customer's own timezone;
  `end_date` is the customer's last active day and is `null` if they haven't
  cancelled), and a `tax_rate` (decimal string, e.g. `"0.0875"`).
- `plans.json`: a list of plans. Each has a `name`, a monthly `base_fee`
  (decimal string, e.g. `"49.00"`), and `meters`: a mapping from meter name to
  an ordered list of pricing tiers. Each tier has `up_to` (an integer, or
  `null` for the last tier) and `unit_price` (decimal string, e.g. `"0.0125"`).
- `events.jsonl`: one usage event per line, in the order we received them,
  with `event_id`, `customer_id`, `meter`, `units`, `ts` (when the usage
  happened) and `received_at` (when we received it).

A directory is **valid input** if it also satisfies all of the following:

- Timestamps are UTC in exactly the form `2026-11-01T06:59:59Z`, between 2000
  and 2099, and every event has `received_at >= ts`.
- Every `timezone` is an IANA zone name, every `plan` names a plan in
  `plans.json`, and `end_date`, when present, is on or after `start_date`.
- `units` are integers from 0 to 10,000,000. Tier `up_to` values strictly
  increase and only the last tier has `up_to: null`. Prices, fees and tax
  rates are non-negative decimal strings with at most 6 decimal places, and
  `tax_rate` is below 1.
- Events may name customers or meters that don't exist in the other files.

## Output

```json
{
  "customer_id": "acme",
  "period": "2026-11",
  "base_fee": "49.00",
  "lines": [
    {"meter": "api_calls", "units": 1234, "amount": "12.34"},
    {"meter": "storage_gb", "units": 0, "amount": "0.00"}
  ],
  "tax": "5.37",
  "total": "66.71"
}
```

Money fields are strings with exactly two decimal places. For a customer id
that isn't in `customers.json`, the tool exits with a non-zero status.

## What the old team remembers

These notes are accurate as far as they go, but they're not a spec. Where
they're vague, the tool's actual behavior is what counts.

- Invoices are per calendar month in the customer's own time zone.
- Event delivery is at-least-once, and a retried delivery reuses the original
  `event_id`. Some clients re-stamp `ts` when they retry.
- Usage that arrives too late for its month ends up on a later invoice.
- Tiers are graduated (each tier's price applies to the units that fall in
  that tier).
- The base fee is prorated for partial months, and tax applies to the whole
  invoice.
