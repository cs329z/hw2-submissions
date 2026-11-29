# Harbor Valley Bank — Account Activity Export (CSV)

Treasury downloads the operating account's activity from the bank portal at month end.
The portal splits a statement period into pages: `bank_export_p1.csv`, `bank_export_p2.csv`, …
(the number of pages varies from month to month).

## Layout of each page

```
Harbor Valley Bank                                         <- preamble line 1
Account Activity Export - Operating Account ****4821       <- preamble line 2
Statement period: 01/01/2026 to 31/01/2026                 <- preamble line 3
Page 1 of 2                                                <- preamble line 4
                                                           <- blank line
Txn ID,Posted,Description,Amount                           <- CSV header
,01/01/2026,Opening balance,"95,018.22"                    <- page 1 only
HVB-2601-0001,02/01/2026,ACH CREDIT ACME OUTFITTERS LLC Inv 004512,"8,750.00"
HVB-2601-0002,02/01/2026,CHECK #1043,"(3,600.15)"
HVB-2601-0003,05/01/2026,WIRE IN FEE,(15.00)
...
,31/01/2026,Closing balance,"98,210.40"                    <- last page only
```

* The first five lines of every page are a preamble, not CSV data. The CSV header follows.
* Values are standard CSV: fields that contain commas are double-quoted.
* **Txn ID** — unique identifier of a bank transaction. Rows with an empty Txn ID are
  balance rows (`Opening balance` on the first page, `Closing balance` on the last page), not transactions.
* **Posted** — the posting date in **DD/MM/YYYY** format (day first).
* **Amount** — credits (money in) are written as `1,234.56`; debits (money out) are written in
  parentheses, `(1,234.56)`. Thousands separators are commas. Balance rows use the same format.
* **Pages overlap.** The portal repeats the last one to three rows of a page at the top of the next
  page. A Txn ID that appears on more than one page is one transaction and must be counted once.
* Opening balance + the sum of all distinct transactions = Closing balance.

## Description conventions used by the bank

| Transaction | Typical description |
|---|---|
| Customer ACH payment | `ACH CREDIT <customer> <invoice reference(s)>` |
| Customer wire | `WIRE IN <customer> REF <invoice reference(s)>` |
| Vendor ACH payment | `ACH DEBIT <vendor> <bill reference>` |
| Cleared check | `CHECK 1043`, `CHK 1043`, `CHECK #1043`, `CHECK NO. 1043`, `CHK#1043` |
| Lockbox deposit | `LOCKBOX DEPOSIT <bank batch number>` (the batch number is the bank's own and does not appear in the company's books) |
| Bank fees | e.g. `MONTHLY MAINTENANCE FEE`, `WIRE IN FEE`, `SERVICE CHARGE - ACH BATCH` |
| Interest | `INTEREST PAID` |
| Returned customer check | `RETURNED ITEM - NSF DEPOSITED CHECK` |

The bank re-types references by hand, so the same reference can be written in several ways:
`INV-004512`, `INV 4512`, `INV004512`, `inv-4512`, `Inv 004512` all mean invoice 4512
(and likewise for `BILL`). A payment that settles several invoices lists all of them, separated by spaces,
commas, `/` or ` + ` (e.g. `INV-004512, inv 4513`). See the reconciliation policy for the exact matching rule.

The bank does not post on weekends or on its holidays (`/app/docs/bank_holidays.csv`).
