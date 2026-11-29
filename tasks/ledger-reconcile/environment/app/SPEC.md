# Monthly revenue report: specification

This document defines what `python -m ledger` must produce. Where the code and
this document disagree, the code is wrong. Payflow, our payment processor,
documents the meaning of every field of its events in
`docs/payflow-events.md`.

## Inputs

- `--events`: a Payflow event export, in JSON Lines format. It can cover any
  span of time, and refunds and disputes in it can belong to charges from
  earlier exports.
- `--rates`: a CSV file with the header `date,currency,usd_per_unit`.
  `usd_per_unit` is the number of US dollars that one unit (major unit) of
  `currency` is worth on `date`. Currency codes are uppercase. Rates are
  published on business days only, so weekends and holidays have no rows.
  There are no rows for USD.

We take payments in USD, EUR, GBP, CAD, JPY and KWD.

## Rules

1. **Which events count.** Count only live-mode events, and count each event
   once. Only four event types affect the report:
   - `charge.succeeded` is a **charge** of the charge's `amount`.
   - `charge.refunded` is a **refund** of the amount refunded by *that event*.
   - `charge.dispute.funds_withdrawn` is a **dispute withdrawal** of the
     dispute's `amount`.
   - `charge.dispute.funds_reinstated` is a **dispute reinstatement** of the
     dispute's `amount`.

   Ignore every other event type.
2. **Amounts.** Convert each amount from the currency's minor unit to major
   units, as described in Payflow's docs.
3. **Reporting month.** Each counted event belongs to the UTC calendar month
   (`YYYY-MM`) of the event's `created` time.
4. **Currency conversion.** Convert each counted event to USD by multiplying
   its major-unit amount by `usd_per_unit` for a particular date:
   - for charges and dispute events, the UTC date of the event's `created` time;
   - for refunds, the UTC date on which the **refunded charge** was created,
     so that a full refund reverses its charge exactly in USD.

   If the rates file has no rate for that date, use the rate from the most
   recent earlier date that has one. USD amounts are already in USD.
5. **Rounding.** Round each counted event's USD value to whole cents, rounding
   halves up: `6.725` becomes `6.73`, and `6.7249` becomes `6.72`. Monthly
   totals are the exact sums of these rounded values.
6. **Totals.** For each reporting month:
   - `gross_usd` is the sum of its charges.
   - `refunds_usd` is the sum of its refunds.
   - `disputes_usd` is its dispute withdrawals minus its dispute
     reinstatements. It is negative in a month where more was reinstated
     than withdrawn.
   - `net_usd` is `gross_usd - refunds_usd - disputes_usd`.
   - `charge_count` and `refund_count` are the numbers of charges and refunds.

## Output (`--output`)

A JSON object with one key for each reporting month that has at least one
counted event. For example:

```json
{
  "2026-03": {
    "charge_count": 2,
    "disputes_usd": "0.00",
    "gross_usd": "31.70",
    "net_usd": "21.70",
    "refund_count": 1,
    "refunds_usd": "10.00"
  }
}
```

Each month's object has exactly these six keys. Money values are strings with
exactly two decimal places, and counts are integers.
