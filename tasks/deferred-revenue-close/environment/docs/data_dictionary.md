# Data dictionary: close input exports

A data directory (for example `/app/data`) holds the four files below. Each export contains the full history up to the end of
the close month's last day in Los Angeles time (policy 2.1). Every close month uses files in this format.

Volume: the October 2026 export in `/app/data` is a small test extract. Production exports, starting with the November 2026
close, can hold up to 250,000 invoices (300,000 invoice lines) and 700,000 webhook events, covering all history since
2025-11-01.

## `events.jsonl`
One JSON object per line: the payment processor's webhook deliveries, in delivery order. Each line has the fields below at
its top level. The rest of the line (`object`, `api_version`, `created`, `data`, `pending_webhooks`, `request`) is the
processor's own event body. It has no accounting meaning and never contradicts the fields below.

| Field | Type | Meaning |
|---|---|---|
| `event_id` | string | Unique per delivery |
| `idempotency_key` | string | Identifies the transaction; retried deliveries share it (policy 1.4) |
| `type` | string | `charge.succeeded`, `refund.succeeded`, `dispute.lost`, `credit_note.issued`, `service.extended`, `charge.failed`, `dispute.created`, `dispute.won` or `invoice.finalized` |
| `livemode` | boolean | `false` for test transactions (policy 1.3) |
| `occurred_at` | string | UTC timestamp, `YYYY-MM-DDTHH:MM:SSZ` |
| `invoice_id` | string | The invoice the event belongs to |
| `currency` | string | `USD`, `EUR`, `JPY` or `KWD`; always the invoice's currency |
| `amount_minor` | integer | Amount in the currency's minor unit (policy 3.1); positive, except `0` on `service.extended` |
| `line_id` | string | Only on `credit_note.issued` and `service.extended` events: the invoice line credited (policy 9) or extended (policy 11) |
| `new_service_end` | date `YYYY-MM-DD` | Only on `service.extended` events: the line's new last day of service (policy 11) |

Guarantees:
- every refund and every lost dispute belongs to an invoice that has at least one counted charge dated on or before it;
- refunds for an invoice never exceed its charges in the invoice currency;
- every credit note and every extension follows a counted charge of its invoice;
- an extension names a `ratable` line, and its `new_service_end` is later than both its own date and the line's service end in
  force before it.

## `invoices.csv`
One row per invoice line.

| Column | Type | Meaning |
|---|---|---|
| `invoice_id` | string | |
| `region` | string | `NA`, `EU`, `JP` or `ME` |
| `currency` | string | Invoice currency |
| `line_id` | string | Unique across all invoices |
| `sku` | string | Key into `catalog.csv` |
| `quantity` | integer | ≥ 1 |
| `service_start` | date `YYYY-MM-DD` | First day of service; for `point_in_time` SKUs, the delivery date |
| `service_end` | date `YYYY-MM-DD` | Last day of service, inclusive; equal to `service_start` for `point_in_time` SKUs |

`service_end` is the service end as invoiced; an extension (policy 11) can move it later.

Guarantees: the first counted charge of an invoice is dated (policy 2.1) on or before the invoice's `service_start` (later
charges can fall during the service period, policy 12); no charge on an invoice is dated after one of its refunds or lost
disputes; all lines of an invoice share the same `service_start`.

## `catalog.csv`
One row per SKU and price period (policy 10).

| Column | Type | Meaning |
|---|---|---|
| `sku` | string | |
| `product_line` | string | `core`, `addon` or `services`; the same on every row of a SKU |
| `recognition` | string | `ratable` or `point_in_time`; the same on every row of a SKU |
| `standalone_price_usd_cents` | integer | Allocation weight per unit (policy 4.1) from `valid_from` on |
| `valid_from` | date `YYYY-MM-DD` | First date the price applies |

Guarantee: every SKU has a price in effect on every event date.

## `fx_rates.csv`
| Column | Type | Meaning |
|---|---|---|
| `date` | date `YYYY-MM-DD` | Calendar date (policy 2.1) |
| `currency` | string | `USD`, `EUR`, `JPY` or `KWD` |
| `usd_per_unit` | decimal string | US dollars per one major unit of `currency`, six decimal places; USD is `1.000000` |

Guarantee: every date that any event falls on has a rate for every currency.

## `/app/ledger/<YYYY-MM>.json`
The general ledger's control totals for a closed month: `recognized_revenue_usd_cents` (all product lines and regions) and
`deferred_closing_usd_cents` (all product lines). These are totals only; the ledger has no per-line detail.
