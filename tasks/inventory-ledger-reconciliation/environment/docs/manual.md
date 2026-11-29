# Inventory Ledger Reconciliation Manual

Version 3 — January 2024. Operations Finance.

Three warehouse systems (A, B and C) each export the transactions they recorded.
The month-end reconciliation starts from the opening stock, applies every
transaction, and reports the final stock, the rejected transactions and the open
backorders.

## 1. Sources of truth

1. This manual describes the reconciliation as originally designed.
2. **Policy memos** in `docs/memos/` change parts of it (section 8).
3. This manual and the memos may be out of date. `/app/history/` holds the legacy
   reconciliation system's actual output for February, March and April 2024.
   Where that historical output disagrees with this manual or the memos, the
   historical behavior is authoritative, and it is still in effect in May.

Each month directory (`/app/data/` for May, and `/app/history/2024-MM/data/`) has
the same files, and each month starts from its own opening stock. Each history
month also has an `output/` directory in the formats of section 9.

## 2. Input files

Each month's input directory contains:

| File | System | Format |
|---|---|---|
| `opening_stock.csv` | — | CSV with header `item,location,quantity` |
| `export_A.csv` | A | CSV with a header row |
| `export_B.jsonl` | B | JSON Lines: one JSON object per line |
| `export_C.txt` | C | Fixed-width text |

Inspect each file to learn its exact layout. Every system records the same
information for each transaction:

| Field | Meaning |
|---|---|
| transaction ID | Unique ID of the transaction (see section 3) |
| timestamp | When it happened, in UTC (format differs per system, see below) |
| type | One of `receipt`, `shipment`, `transfer`, `adjustment`, `void` |
| item | Item code (receipt, shipment, transfer, adjustment) |
| location | Location code (receipt, shipment, adjustment); source location (transfer) |
| destination | Destination location (transfer only) |
| quantity | Positive integer (receipt, shipment, transfer, adjustment) |
| target | Transaction ID being voided (void only) |

Fields that do not apply to a transaction type are empty or absent.

Timestamp formats (all UTC):

- System A: ISO 8601, e.g. `2024-05-15T14:03:22Z`
- System B: Unix epoch seconds as an integer, e.g. `1715781802`
- System C: `MM/DD/YYYY HH:MM:SS` (24-hour clock), e.g. `05/15/2024 14:03:22`

Quantities are always positive integers, never zero. System C writes thousands
separators (e.g. `1,200` means 1200).

## 3. Codes and IDs

Transaction IDs, item codes and location codes all have the form `PREFIX-NUMBER`:

- Transaction IDs: prefix is the system letter (`A`, `B` or `C`), e.g. `A-0042`
- Item codes: prefix `SKU`, e.g. `SKU-0007`
- Location codes: prefix `WH`, e.g. `WH-03`

Codes may appear in inconsistent formatting. Two codes are the same if they match
after applying all of these:

- comparison is case-insensitive (`b-0042` = `B-0042`)
- surrounding whitespace is ignored (`" A-0042 "` = `A-0042`)
- the number is compared as an integer, so leading zeros do not matter
  (`A-42` = `A-0042`)

Transaction IDs with different prefixes are different transactions (`A-0042` and
`B-0042` are unrelated). A void may target a transaction from any system. Each
month's transaction IDs are independent of other months.

Canonical form, used in all output: uppercase prefix, a hyphen, and the number
zero-padded to a fixed width — 4 digits for transaction IDs and item codes
(`B-0042`, `SKU-0007`), 2 digits for location codes (`WH-03`).

## 4. Processing order

1. Apply `opening_stock.csv` first, before any transaction.
2. Then process all transactions from all three exports in order of timestamp,
   earliest first.
3. Transactions with equal timestamps are processed in file order (A, then B, then
   C), and within a file in row order (top to bottom).

## 5. Duplicates

Transactions with the same transaction ID (after normalization, section 3) are
copies of one transaction. Only the copy with the earliest timestamp is used; all
other copies are ignored entirely, even if their contents differ. Ignored copies
are not rejections: they do not appear in any output file.

## 6. Transaction types and backorders

Stock is tracked per (item, location) pair and starts at the opening stock
quantity, or 0 if the pair is not in the opening stock.

- **receipt**: add `quantity` to (item, location).
- **shipment**: a customer order for `quantity` units from (item, location). Ship
  as many units as are in stock right now (up to `quantity`) and subtract them;
  the unfilled remainder becomes a backorder. A shipment is never rejected for
  lack of stock.
- **transfer**: subtract `quantity` from (item, location) and add it to
  (item, destination).
- **adjustment**: a physical count. Set (item, location) to exactly `quantity`,
  replacing its previous value.
- **void**: cancel the target transaction by reversing its change, at the void's
  own position in the processing order (earlier transactions are not recomputed):
  - voiding a receipt subtracts its quantity from its (item, location)
  - voiding a shipment removes its backorder, if any, from the queue and adds the
    units already shipped for it (initially and from later fills) back to its
    (item, location)
  - voiding a transfer subtracts its quantity from the destination and adds it
    back to the source

**Backorders.** Each (item, location) pair has a queue of backorders: the unfilled
remainders of shipments, in the order those shipments were processed. Whenever a
transaction increases the stock of a pair with waiting backorders — a receipt, the
destination of a transfer, an adjustment, or a void that adds units back — the
units are immediately used to fill the queue, before the next transaction is
processed: the oldest waiting backorder takes as many units as are available, up
to its unfilled quantity, and those units are subtracted from stock; when it is
completely filled it leaves the queue and the next oldest is filled the same way,
until the queue is empty or stock is 0. A transaction that adds no units does not
trigger filling.

## 7. Rejections

A rejected transaction changes nothing. Reject a transaction when:

1. **Insufficient stock.** A transfer, or a void, would make the quantity at a
   location it takes units from negative (for example, voiding a receipt whose
   units were already shipped or used to fill backorders). Receipts, shipments
   and adjustments are never rejected.
2. **Same-location transfer.** A transfer whose source and destination are the
   same location (after normalization, section 3).
3. **Invalid void.** A void is valid only if its target:
   - exists in the exports (as the copy that is used, section 5),
   - is a `receipt`, `shipment` or `transfer` (not an `adjustment` or a `void`),
   - was not itself rejected,
   - has not already been cancelled by an earlier valid void, and
   - comes earlier than the void in the processing order (section 4).

   Any other void is rejected.

No other transactions are rejected.

## 8. Policy memos

A memo changes a policy from its **effective time** (UTC) onward: it applies to
transactions whose timestamp is at or after that time. A memo applies to every
location unless it names one. When several memos change the same policy for a
transaction, the one with the latest effective time applies; if a location-specific
memo and a general memo have the same effective time, the location-specific memo
applies. A memo dated in an earlier month still applies in later months until a
later memo changes the same policy.

## 9. Output

Write three CSV files to `/app/output/`. Codes are in canonical form (section 3)
and quantities are plain integers (no thousands separators).

**`final_stock.csv`** — header `item,location,quantity`, then one row per
(item, location) pair whose final quantity is greater than 0.

**`rejected.csv`** — header `txn_id`, then one row per rejected transaction.

**`backorders.csv`** — header `txn_id,item,location,quantity`, then one row per
shipment that still has a waiting backorder after all transactions are processed,
with its unfilled quantity.

Row order does not matter in any file.
