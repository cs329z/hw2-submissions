# Quarterly revenue close

You are the analyst on duty for the quarterly close at a small cross-border
online store. The controller has sent you the memo below, together with one
quarter's exports as a worked example: `orders.csv`, `refunds.csv` and
`fx_rates.csv`, in `/app/data`. Those three files are the exports for
**2025 Q3**.

Your job is not to report one quarter's figures by hand. The close happens every
quarter, so **build the tool that does it** — see *What to deliver* at the
bottom for the exact interface it must have.

---

## Memo: revenue recognition policy

**From:** Controller
**Re:** How we close a quarter

We report on the Pacific calendar, so a quarter opens and closes at midnight
`America/Los_Angeles`. Both exports timestamp everything in UTC, which is a
recurring source of mistakes at the quarter boundary, so please be careful about
which side of the boundary an order actually falls on, and bear in mind that the
offset between UTC and our calendar is not the same all year. An order's quarter
is fixed by when the customer placed it.

Both the orders and the refunds export come out of the operational system
append-only: a row records the state of a record at the moment it was written,
not the final state. An order that was edited after it was placed therefore
appears more than once under the same `order_id`, and a refund that was adjusted
appears more than once under the same `refund_id`. In each case the row with the
most recent `updated_at` is the one that reflects reality, and the earlier rows
are superseded in full — their amounts and their statuses both. Please do not
assume that only one of the two exports has this problem, or that the newest row
is the one further down the file; the exports are not sorted.

There is a second, separate problem with the orders export, and the
supersession rule above does not catch it: the till sometimes replays a sale, so
the export emits one sale twice under **two different `order_id`s**. These are
not edits to one order, they are two records of the same event. A sale is a
sale, so count it once — once in the revenue and once in the count. The export
carries enough to tell a replayed sale apart from two genuinely separate ones.

We recognise revenue only on orders that reached `completed`. Orders sitting in
`cancelled` or `pending` contribute nothing, and what matters is the status on
the authoritative row.

Our customers pay in their own currency, so everything has to be brought back to
US dollars. Use the rate that applied on the Pacific calendar date the order was
placed — not a quarter average, and not the latest rate in the file, since the
rates move over a quarter and we would be restating history. Note that
`fx_rates.csv` comes from our bank and only carries days on which the bank
published: there is nothing on weekends, nothing on market holidays, and
occasionally nothing for a longer stretch when the bank has an outage. Where an
order falls on a date with no published rate, use the most recent published rate
before it, however far back that turns out to be. Our base currency is listed at
a rate of exactly 1.0, so it needs no special handling.

Refunds belong to the quarter of the order they reverse, never to the quarter in
which we happened to issue them. A refund against an order from the quarter we
are closing still reduces that quarter's revenue even if we paid it out months
later, and a refund we issued during the quarter against an older order does not
touch this quarter at all. Convert a refund at the same rate you used for the
order it reverses. Refunds against orders we are not recognising for the quarter
are simply out of scope.

Finally, a word on the order count, which the board reads as a count of sales we
actually kept. An order whose refunds add up to the full order amount or more —
compared in the order's own currency, against the authoritative figures — was
not a sale we kept, so it must not appear in that count. Its refund still
reduces revenue in the ordinary way; it is only the count that excludes it.

Net revenue is the gross revenue we recognise for the quarter less the refunds
attributed to it.

---

## What to deliver

Write an executable Python program at **`/app/reconcile.py`**. It will be run as:

```
python3 /app/reconcile.py --data <DIR> --quarter <QUARTER> --out <PATH>
```

- `--data <DIR>` is a directory holding `orders.csv`, `refunds.csv` and
  `fx_rates.csv`, with exactly the same columns as the files in `/app/data`.
- `--quarter <QUARTER>` is a quarter written as `YYYYQn`, for example `2025Q3`
  or `2026Q1`.
- `--out <PATH>` is the file to write the result to.

All three arguments are always supplied, in long `--name value` form. The
program must accept them in any order, write its result to `--out`, and exit
with status `0`.

The file written to `--out` must be a JSON object with exactly these four keys:

```json
{
  "net_revenue_usd": 0.0,
  "gross_revenue_usd": 0.0,
  "refunds_usd": 0.0,
  "orders_counted": 0
}
```

`gross_revenue_usd` is the US dollar value of the orders recognised for the
requested quarter, `refunds_usd` the US dollar value of the refunds attributed
to it, `net_revenue_usd` the difference, and `orders_counted` the order count
described in the memo's closing paragraph. Anything the program prints to stdout
or stderr is ignored.

**Your program will be graded by running it on several different exports, for
several different quarters — not only on the files in `/app/data` and not only
on 2025 Q3.** Every export it is run on has the same three filenames and the
same columns, and every quarter it is asked for is one the given export covers.
Nothing beyond that is guaranteed: do not hard-wire figures, dates, the
UTC-to-Pacific offset, or anything else specific to the example export.

Each run is scored on its own, and within a run each of the four keys is scored
independently. The three dollar figures are accepted within **±5.00** of the
correct value; `orders_counted` must be exactly right. So report your best
figure for every key on every run.

The exports are uncleaned production data. Check them rather than assuming they
are well formed.

`python3` and `pandas` are installed. No network access is required.
