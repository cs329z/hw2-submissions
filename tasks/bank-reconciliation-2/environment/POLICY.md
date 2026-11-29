# Cedar & Pine Outfitters: monthly cash reconciliation policy

Each month we reconcile our books (cash account 1010) with the bank statement. Every
month has its own folder, for example `data/2026-10/`, with the three files below.
Notices we receive from the bank and from our card processor are kept in `/app/docs/`.

## The files

**`ledger.csv`** is our books, exported from the accounting system: `entry_id`, `date`
(YYYY-MM-DD), `reference`, `description`, `debit`, `credit`. In our books a **debit is
money in** and a **credit is money out**. The first row, `BALANCE FORWARD`, is the
opening book balance, not a transaction.

**`bank_statement.csv`** is the bank's export: `Txn ID`, `Posting Date` (MM/DD/YYYY),
`Description`, `Debit`, `Credit`, `Balance`. The bank uses the opposite labels: a
**bank debit is money out** of our account and a **bank credit is money in**. Amounts
may contain thousands separators. `Balance` is the running balance after each line; the
last line's balance is the bank closing balance.

**`prior_outstanding.json`** lists what was still open at the end of last month:
`deposits_in_transit` (customer deposits and card sales) and `outstanding_checks`, each
with `entry_id`, `date`, `reference`, `description` and a positive `amount`. These items
were recorded in last month's books, so they are not in this month's `ledger.csv`.

## Matching bank lines to our entries

- **Checks and electronic payments** carry a reference: the check number (`1052`) or the
  ACH id (`ACH-2004`). When one clears, the bank line's description contains the same
  reference in the bank's own format.
- **Customer deposits** are recorded with the invoice number as reference, but the bank
  does not know it: a bank deposit line shows only the bank's own deposit number
  (`DEPOSIT #48213`, `REMOTE DEPOSIT #48214`). A bank deposit is made up of one or more
  of our customer deposits that have the same ledger date; it posts 0 to 3 days after
  that date, and its amount is their exact total.
  - Different combinations of our deposits can add up to the same amount, so a bank
    deposit can look as if it fits more than one combination.
  - But each of our deposits went to the bank at most once, and every bank deposit line
    is made up of our customer deposits. So there is exactly one way to match all of a
    month's bank deposits at the same time, and that is the right matching.
- **Card sales.** We record each day's card sales as one entry, gross, with reference
  `CARD-MMDD` (for example `CARD-1015` for October 15). Our card processor, Spruce
  Payments, pays each day's sales out on the next bank business day after that day. All
  the days paid out on the same business day are combined into one payout, and Spruce
  keeps a fee from it: a percentage of the payout's gross total, rounded half up to the
  cent (a fee of exactly half a cent is rounded up). The percentage is the one in effect
  on the payout date, as set by Spruce's pricing notices in `/app/docs/`; it was 2.65%
  when this policy was written. The bank line (`SPRUCE PAYMENTS SETTLEMENT ...`) shows
  the payout's net amount, gross total minus fee, and matches the card sales entries it
  pays out.
- **Bank business days** are Monday to Friday, except these bank holidays: 2026-10-12,
  2026-11-11, 2026-11-26 and 2026-12-25. The bank posts nothing on other days.
- Items in `prior_outstanding.json` are matched the same way as this month's entries.
- Lines starting with `RETURNED ITEM` are customer checks that bounced after we deposited
  them. They are unrecorded bank items.
- Bank lines that match none of our entries (fees, interest, bounced checks, payments we
  have not booked) are **unrecorded bank items**.

## Entries that need special handling

- **Duplicates.** An entry with exactly the same date, reference, description and amount
  as an earlier entry in the same ledger is a duplicate (the earlier one is the real
  entry). Look for duplicates first: a duplicate is not a real transaction, so it never
  matches a bank line, never cancels a check, and is never in transit or outstanding.
  It must be reversed in our books.
- **Voided checks.** An entry whose description starts with `VOID check` cancels the
  check with the same reference, whether that check was written this month or is listed
  in `prior_outstanding.json`. Neither the check nor its VOID entry is outstanding.
- **Amount errors.** If a check or electronic payment matches a bank line by its
  reference but the amounts differ, the bank is right and we recorded the entry wrong:
  an **amount mismatch**.
- **Stale checks.** A check of ours that has still not cleared (and has not been voided)
  on the last day of the month, and was written more than 60 days before that day (61
  days or more), is stale. We reverse stale checks in our books, so a stale check is not
  an outstanding check.

## What is still open at month end

- **Deposits in transit:** our customer deposits and card sales, this month's or carried
  over, that no bank line matches (at the amount we recorded).
- **Outstanding checks:** our payments, this month's or carried over, that no bank line
  matches, except voided and stale checks.

## The output

The script is run as `python3 /app/reconcile.py <month folder>` and must write
`<month folder>/reconciliation.json` with these keys:

| Key | Value |
|---|---|
| `month` | the month reconciled, e.g. `"2026-10"` |
| `bank_closing_balance` | the bank's balance after the last statement line |
| `book_closing_balance` | `BALANCE FORWARD` plus all ledger debits minus all ledger credits, as recorded |
| `deposits_in_transit` | `entry_id`s of the deposits in transit |
| `outstanding_checks` | `entry_id`s of the outstanding checks |
| `stale_checks` | `entry_id`s of the stale checks |
| `unrecorded_bank_items` | `Txn ID`s of the unrecorded bank items |
| `duplicate_ledger_entries` | `entry_id`s of the duplicates (the later copies) |
| `amount_mismatches` | a list of `{"entry_id": ..., "txn_id": ...}`, one per amount error |
| `card_fees` | the total of the fees Spruce kept from the card payouts on this month's statement |
| `adjusted_bank_balance` | bank closing balance, plus deposits in transit, minus outstanding checks |
| `adjusted_book_balance` | book closing balance, plus unrecorded bank credits, minus unrecorded bank debits, minus the effect of each duplicate (subtract a duplicate deposit, add back a duplicate payment), plus for each amount mismatch the bank amount minus the recorded amount (money in counted positive, money out negative), minus the card fees, plus the stale checks |
| `difference` | adjusted bank balance minus adjusted book balance |

Amounts are JSON numbers in dollars, rounded to the cent. Lists of ids can be in any
order but must not repeat an id. When everything has been found, the two adjusted
balances are equal and `difference` is 0. A difference of 0 does not prove the lists are
right, though: some mistakes change both adjusted balances by the same amount.
