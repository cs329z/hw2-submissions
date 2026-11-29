# Payout reconciliation runbook

Every morning `reconcile.py` checks two things:

1. Each payout that Paystream (our payment processor) sent to the bank equals the transactions it contains.
2. Each order in our shop's ledger was charged and refunded the amounts the ledger says.

## Input files (`--data-dir`, default `/app/data`)

| File | What it is |
|---|---|
| `exports/balance_transactions_YYYY-MM-DD.csv` | Paystream's daily export of balance transactions, one file per day |
| `ledger.csv` | Our shop's orders |
| `bank_deposits.csv` | Paystream deposits that arrived in our bank account, in USD cents |
| `currencies.csv` | Every currency Paystream can settle, with its number of minor-unit digits (ISO 4217) |

### Exports

Columns: `id, created, type, order_id, currency, amount, exchange_rate, fee, payout_id`.

- `type` is `charge`, `refund` or `dispute`. Transaction `id`s are unique.
- Each export covers 26 hours (from 22:00 UTC the day before until midnight), so a transaction can
  appear in more than one file.
- `amount` is a signed integer in the smallest unit of `currency`; `currencies.csv` gives the number of
  minor-unit digits (2 for `usd`, so `1500` is $15.00; 0 for `jpy`, so `1500` is ¥1,500).
  Charges are positive; refunds and disputes are negative.
- `exchange_rate` is the USD value of one unit of `currency` that Paystream used for that transaction.
- `fee` is Paystream's processing fee for the transaction, in USD cents.
- `payout_id` is the payout the transaction was paid out in. Empty means not paid out yet.

### Paystream pricing (from our contract)

- Processing: 2.9% + 30¢ per charge, and $15.00 per dispute. These are the `fee` column.
- Currency conversion: 1% on every transaction that is not in USD, charges and refunds alike.
  This fee is not shown in the exports.

Paystream pays out in USD and doesn't document exactly how it computes a payout from its transactions,
and it has changed such details before without announcing them.
`bank_deposits.csv` shows what it actually paid. A payout that ties out matches its deposit to the cent;
anything else is money we need to chase, so the report has to compute every payout from the exports
and compare, never take the amount from the bank file.

## The report (`--out`, default `/app/output/report.json`)

### Payouts

One entry for every payout that appears in the exports:

- `computed_cents`: what Paystream owes us for that payout, in USD cents, computed from its transactions.
- `bank_cents`: the matching deposit from `bank_deposits.csv`, or `null` if it hasn't arrived.
- `status`: `match` if the deposit equals `computed_cents`, `mismatch` if it differs,
  `missing_deposit` if there is no deposit yet.

### Order issues

The ledger stores amounts in major units of the order's currency (`49.99` for €49.99, `1500` for
¥1,500), with upper-case currency codes. Compare like with like, in the order's currency.
Count every transaction for these checks, paid out or not.

| Issue | When |
|---|---|
| `missing_payment` | A ledger order has no charge transaction. |
| `unknown_order` | A charge's `order_id` is not in the ledger. |
| `amount_mismatch` | A charge's amount differs from the ledger `total`. |
| `refund_mismatch` | The order's refund transactions add up to a different amount than the ledger `refunded`. Disputes are not refunds. |

An order can have more than one issue; report each one.

### Format

```json
{
  "payouts": [
    {"payout_id": "po_...", "computed_cents": 123456, "bank_cents": 123456, "status": "match"},
    {"payout_id": "po_...", "computed_cents": 98765, "bank_cents": null, "status": "missing_deposit"}
  ],
  "order_issues": [
    {"order_id": "ord_...", "issue": "amount_mismatch"}
  ]
}
```

List order issues once per (order, issue) pair. The order of entries in each list does not matter.
