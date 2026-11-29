# Northwind Outdoor Co. — Month-End Cash Reconciliation Policy

Account: Harbor Valley Bank operating account ****4821.
Owner: M. Okafor, Controller.

Each month we prove that the cash balance in our books agrees with the bank, and we
explain every difference. This document defines exactly how.

---

## 1. Inputs

Each month has its own directory named after the period, `YYYY-MM` (for example
`2026-10`). It contains:

| File | Contents |
|---|---|
| `bank_export_p1.csv`, `bank_export_p2.csv`, … | The bank's account activity for the month. Format: `bank_export_format.md`. |
| `ledger_cash.csv` | Export of the general-ledger (GL) cash account. |
| `prior_outstanding.csv` | GL entries from earlier months that had **not** cleared the bank by the end of the previous month. Same columns as `ledger_cash.csv`. |

### `ledger_cash.csv` / `prior_outstanding.csv` columns

`entry_id, date, type, method, reference, check_no, counterparty, memo, debit, credit`

* `date` is ISO `YYYY-MM-DD`.
* `type` is `opening_balance`, `receipt`, `payment` or `void`.
* `method` is `ach`, `wire`, `lockbox` or `check`.
* `reference` is the invoice (`INV-000123`) or vendor bill (`BILL-000123`) the entry settles, if any.
* `check_no` is set for check payments.
* Exactly one of `debit` / `credit` is filled. **Debit increases cash, credit decreases cash**, so the
  entry's signed amount is `debit − credit`.

Important details:

* The row with `type = opening_balance` is the book balance at the start of the period. It is not a
  transaction and is never matched.
* The GL export is run a few days after month end, so it **also contains entries dated after the last
  day of the period**. Those belong to next month's reconciliation and must be ignored completely
  (they are not part of the book balance and are not outstanding items).
* Prior outstanding items are already included in the opening book balance; they are only listed so that
  they can be matched when they clear.
* **Voided checks.** When a check is cancelled before it is cashed, accounting records a `void` entry: same
  `check_no`, opposite amount (a debit), `method = check`. A `void` entry dated within the period voids the
  check with the same `check_no`, which may be from this period or from `prior_outstanding.csv` (e.g. a stale
  check voided this month). A voided check and its void entry never reach the bank: **both are excluded from
  the ledger pool** (never matched, never outstanding). An in-period void entry still counts in the book balance
  like any other in-period entry.

## 2. Definitions

* **Period**: the calendar month named by the directory, first to last calendar day inclusive.
* **Business day**: Monday to Friday, **excluding the bank holidays listed in `/app/docs/bank_holidays.csv`**
  (the bank's published calendar for 2026–2027; the bank neither posts nor processes on those days).
* **Signed amount**: positive means cash in, negative means cash out — for both bank and ledger.
* **Bank transactions**: every row with a non-empty Txn ID across all export pages, each distinct Txn ID once.
* **Ledger pool**: all `ledger_cash.csv` entries dated within the period (excluding the opening balance row),
  plus every entry in `prior_outstanding.csv`, minus voided checks and their void entries (section 1).

## 3. Matching

Perform the passes in this order. A bank transaction or ledger entry that is matched in one pass is not
available to any later pass.

### Pass 1 — Reference match
A bank transaction whose description contains one or more **reference tokens** is matched to the ledger-pool
entries carrying those references, provided the sum of their signed amounts equals the bank amount.
Customers sometimes settle several invoices with one payment; the bank then lists every invoice in the
description (e.g. `ACH CREDIT ACME OUTFITTERS INV-004512, inv 4513`), and the single bank transaction matches
all of those ledger receipts as one match group. Every token in the description must be matched.

* A reference token is `INV` or `BILL` in any letter case, followed directly by an optional single space
  or hyphen, followed by digits. The reference number is the integer value of those digits (leading zeros
  are not significant). Example: `inv 4512`, `INV-004512` and `INV004512` all equal ledger reference
  `INV-004512`.
* `INV` references only match `INV` references and `BILL` only match `BILL`.

### Pass 2 — Check match
A bank transaction whose description starts with `CHECK` or `CHK` is a cleared check. Its check number is
the first run of digits in the description. It is matched to the ledger-pool entry with the same `check_no`.

* If the signed amounts are equal, it is a normal match.
* If the amounts differ, the bank is right and our books contain a **recording error** (typically a keying
  error). Report the pair under `exceptions`. The pair is reconciled — neither side is outstanding or
  bank-only — and the books need a correcting entry of `bank amount − ledger amount`.

### Pass 3 — Lockbox deposits
Customer checks mailed to our lockbox are recorded in the GL individually (`method = lockbox`), but the bank
deposits them in batches and does not itemize them: the bank shows a single `LOCKBOX DEPOSIT …` credit.

* **Eligible receipts** for a lockbox deposit are unmatched ledger-pool entries with `method = lockbox`, dated
  **on or after the third business day before the deposit's posting date and strictly before the posting
  date**, counting business days as defined in section 2. (A deposit posted Thursday can contain receipts dated
  Monday, Tuesday or Wednesday of that week; a deposit posted Monday can contain receipts dated the previous
  Wednesday, Thursday or Friday; if a bank holiday falls in between, the window reaches one business day further
  back.)
* The deposit matches the combination of **1 to 5** eligible receipts whose signed amounts sum exactly to the
  deposit amount. Treasury guarantees that for every lockbox deposit exactly one such combination exists,
  so the order in which deposits are processed does not matter.
* Each lockbox deposit forms one match group containing one bank transaction and all of its receipts.

### Pass 4 — Unmatched items
* Every bank transaction still unmatched is a **bank-only item** — something the bank recorded that our
  books have not. Classify it from its description (case-insensitive), checking in this order:
  1. contains `RETURNED ITEM` → `returned_item`
  2. contains `INTEREST` → `interest`
  3. contains `FEE` or `SERVICE CHARGE` → `fee`

  Every bank-only item falls into one of these categories.
* Every ledger-pool entry still unmatched is **outstanding**: if its signed amount is positive it is a
  **deposit in transit**; if negative it is an **outstanding payment**. (Old prior-month items that still
  have not cleared stay outstanding.)

## 4. Balances

All arithmetic must be exact to the cent.

* `bank_closing_balance` — the `Closing balance` row of the bank export.
* `book_closing_balance` — opening balance + the signed amounts of all ledger entries dated within the period.
* `adjusted_bank_balance` = `bank_closing_balance` + signed amounts of all deposits in transit and outstanding
  payments (outstanding payments are negative, so they reduce it).
* `adjusted_book_balance` = `book_closing_balance` + signed amounts of all bank-only items
  + Σ (`bank_amount − ledger_amount`) over all exceptions.
* `difference` = `adjusted_bank_balance − adjusted_book_balance`. A correct reconciliation has a difference of
  `0.00`.

## 5. Output format

The reconciliation is one JSON object:

```json
{
  "period": "2026-01",
  "bank_closing_balance": "98210.40",
  "book_closing_balance": "101377.15",
  "matches": [
    {"bank_txn_ids": ["HVB-2601-0001"], "ledger_entry_ids": ["GL-202512-0391"]},
    {"bank_txn_ids": ["HVB-2601-0004"], "ledger_entry_ids": ["GL-202512-0402", "GL-202601-0003", "GL-202601-0005"]}
  ],
  "exceptions": [
    {"bank_txn_id": "HVB-2601-0031", "ledger_entry_id": "GL-202601-0040",
     "bank_amount": "-1250.00", "ledger_amount": "-1520.00"}
  ],
  "bank_only": [
    {"bank_txn_id": "HVB-2601-0058", "category": "interest", "amount": "17.09"}
  ],
  "deposits_in_transit": ["GL-202601-0075"],
  "outstanding_payments": ["GL-202512-0320", "GL-202601-0071"],
  "adjusted_bank_balance": "101204.03",
  "adjusted_book_balance": "101204.03",
  "difference": "0.00"
}
```
(A made-up month; the IDs and amounts only illustrate the shape and do not add up.)

* Every normal match (passes 1–3) appears exactly once in `matches`. Voided checks and void entries appear nowhere
  in the output (but in-period void entries are part of `book_closing_balance`). Check pairs with differing amounts appear
  only in `exceptions`.
* All bank-only items appear in `bank_only`; all outstanding entries appear in `deposits_in_transit` or
  `outstanding_payments`, identified by `entry_id`.
* Amounts are signed decimal strings with exactly two decimals and no thousands separators (`"-1250.00"`).
* The order of list elements, and of IDs within a match, is not significant.
