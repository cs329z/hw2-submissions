# Harbor Valley Water nightly billing: input data dictionary

Maintained by CIS Operations. It describes the six extracts that `run_nightly.sh`
reads from `<in_dir>` each night, and the situations that occur in production
nights. Production data stays within what is written here.

General rules for every file:

- Files are UTF-8 text, one record per line, each line ending in `\n`. There are
  no blank lines, no carriage returns and no trailing spaces.
- `.psv` files are pipe-delimited and start with a header line. No field ever
  contains a `|`.
- Dates are `YYYY-MM-DD`, calendar dates in Pacific time.
- Amounts are plain decimals with exactly two decimal places and no thousands
  separators or currency signs.

## run.txt

Three `key=value` lines in this order:

| key        | value                                              |
|------------|----------------------------------------------------|
| `run_date` | the business date being billed, any day of the year |
| `batch`    | 5-digit batch number, e.g. `40397`                 |
| `cycle`    | 2-digit billing cycle `01`..`20`                   |

## accounts.psv: master extract for tonight's cycle

`acct_id|name|class|route|service_addr|meter_size|autopay|bal_fwd|bal_date`

A night has 200-400 accounts on 7-14 routes. Records are grouped by route.

| field          | format / range |
|----------------|----------------|
| `acct_id`      | 1-8 digits, no leading zeros, unique in the file. Most ids have 5-8 digits. Accounts opened before 1991 kept their original 1-3 digit ids (a few percent of accounts, mostly 3-digit). Some ids have 4 digits. |
| `name`         | 1-40 bytes of UTF-8. Personal names are mixed case (`Maria Lopez`, `Tim G. Castellanos`). Businesses use their trading name (`Harbor Feed`, `Westbay Paper Mill`). |
| `class`        | `R` residential, `C` commercial, `I` industrial |
| `route`        | `RT` followed by 1-3 digits with no leading zeros (`RT7`, `RT42`, `RT318`) |
| `service_addr` | 1-40 printable ASCII characters (`4410 W Harbor View Blvd Unit 1203`) |
| `meter_size`   | inches: `5/8`, `3/4` or `1` for R; `1`, `1.5`, `2` or `3` for C; `3`, `4` or `6` for I |
| `autopay`      | `Y` or `N` |
| `bal_fwd`      | unpaid amount carried from an earlier bill. `0.00` when nothing is owed, otherwise between `0.50` and `60000.00` |
| `bal_date`     | empty when `bal_fwd` is `0.00`. Otherwise the issue date of the bill that is still unpaid, between 1 and 400 days before the run date. A bill is due 21 days after it is issued. |

Commercial and industrial balances of 1000.00 or more are often from a bill issued in the last 6-20 days that is not yet due.

Names:

- Joint holders and many businesses have a `&` in the name (`Ruiz & Sons Plumbing`,
  `Maria Smith & James`).
- About one name in ten has accented letters from the Latin-1 Supplement block
  (`José Ñúñez`, `Søren Strauß`, `Åsa Côté`). They are stored as UTF-8, so each
  accented letter takes two bytes.
- Names longer than 24 characters are common.

## reads.psv: meter reads uploaded since the last run

`acct_id|read_date|prev_date|reading|prev_reading|read_type`

| field          | format / range |
|----------------|----------------|
| `acct_id`      | as in accounts.psv |
| `read_date`    | date of this read |
| `prev_date`    | date of the previous read; the period is 25-35 days long |
| `reading`, `prev_reading` | register values, zero-padded to the register width: 5 digits on meters up to 2", 7 digits on 3", 4" and 6" meters |
| `read_type`    | `A` actual, `E` estimated by the handheld, `R` rebill |

- `A` and `E` reads are taken 1-5 days before the run date.
- An `R` (rebill) read re-bills an earlier period after a meter test or a misread.
  Its `read_date` is 30-400 days before the run date.
- Read periods fall anywhere in the calendar year. Rebills in particular cover
  any past period, and some periods span the March or November daylight-saving
  change.
- A register that passes its maximum (99999 or 9999999) starts again at zero,
  so `reading` can be smaller than `prev_reading`.
- Consumption can be zero (vacant premises). Residential use is up to about 4
  CCF/day, commercial up to about 45, industrial up to about 1500.
- Lines are in route walk order. A handheld that re-syncs sends the same meter
  twice. The second line for an `acct_id` comes later in the file, sometimes
  dated a day later.
- Accounts closed after the master extract is cut (18:00) still send their final
  read. Their `acct_id` is not in accounts.psv. A typical night has a few.
- Some accounts on the cycle send no read.

## rates.psv: Schedule W-1 tariff in force tonight

`kind|code|tier|upto|amount`. The tariff changes from time to time, so the
values below are typical ranges, not constants.

| kind     | code       | tier, upto | amount |
|----------|------------|------------|--------|
| `BASE`   | meter size, one line for each of the 8 sizes | both empty | monthly service charge, 2 decimals (17.00-660.00) |
| `TIER`   | class `R`, `C` or `I` | block number from 1, top of the block in CCF per 30 days. The last block of a class has `upto` 999999 | price per CCF, 4 decimals (3.2000-7.4000) |
| `REVIEW` | class | both empty | average CCF/day above which the bill is reviewed: a whole number or one decimal such as `2.5` (R 2-3, C 25-30, I 2000-2500); empty (`REVIEW|C|||`) while Rates is revising that class's level |

R has 3 blocks (upto 6, 16-24, 999999), C has 2 (upto 80-150, 999999) and I
has 1.

## adjustments.psv: memos keyed by Customer Service today

`acct_id|amount|memo|entered_by`

| field        | format / range |
|--------------|----------------|
| `acct_id`    | usually an account billed tonight. Some memos are keyed for accounts that get no bill tonight. An account can have several memos. |
| `amount`     | `12.50` is a charge and `-12.50` a credit. Memos keyed on the Aquatrak terminal at the Eastside counter (in use since 1998) write credits with a `CR` suffix instead, e.g. `12.50CR`. A voided memo has a zero amount: `0.00`, or `0.00CR` from Aquatrak. Amounts run from 0.00 to 1900.00. |
| `memo`       | upper-case text of up to 30 characters, see below |
| `entered_by` | user id: `CSRnn`, `BILLnn`, `COLLnn`, or `AQTnn` for the Aquatrak terminal |

Memo texts in use:

- `LEAK ...` leak credits under Rule 7.3: `LEAK CREDIT 04/26`, `LEAK ADJ PER RULE 7.3`,
  `LEAK REPAIRED - CREDIT`
- `LEAKAGE ADJ ...` 2015 leak-forgiveness programme: `LEAKAGE ADJ PROGRAM 2019`,
  `LEAKAGE ADJ nn PCT`, where nn is the share of the leak that the programme
  forgives, 10 to 100 in steps of 5 (`LEAKAGE ADJ 50 PCT`, `LEAKAGE ADJ 100 PCT`),
  `LEAKAGE ADJ - PLUMBER INVOICE`
- `WAIVE...` fee waivers: `WAIVE LATE FEE`, `WAIVE RECONNECT FEE`, `WAIVED NSF FEE`
- `METER SWAP ...`: `METER SWAP CREDIT`, `METER SWAP FINAL READ`, `METER SWAP ADJ`
- anything else: `BILLING ADJ TKT-4821`, `ADJ PER SUPERVISOR`, `COURTESY CREDIT`,
  `RETURNED CHECK FEE`, `PRIOR READ CORRECTION`

Leak credits can be larger than half of the bill's usage charge. Large credits
can take a bill to zero or below.

## holds.psv: Collections holds

`acct_id|hold_code|hold_until`

- The file always has its header line. On some nights it has no records.
- `hold_code` is `DISPUTE`, `BANKRUPTCY`, `MEDICAL` or `PAYPLAN`.
- `hold_until` is empty (until further notice), or a date from 60 days before
  to 90 days after the run date. Holds whose date has passed are not removed
  until Collections cleans the file.
- Most holds are on accounts with a balance forward. A few are on accounts
  that owe nothing.

## Situations that occur in production nights

All of the following occur in production, and a typical night has most of them:

- duplicate reads for a meter, register rollovers, zero consumption, estimated
  reads (including on industrial meters), and rebill reads for periods up to 400
  days back
- read periods and balance dates that span a daylight-saving change, and run
  dates on any day of the year (including the weeks just before the November
  change)
- reads for accounts that are not in the master extract (closed tonight), and
  accounts on the cycle with no read
- account ids of any length from 1 to 8 digits
- names with `&`, names with Latin-1 accented letters, and names longer than 24
  characters (in characters or in bytes)
- charges, minus-sign credits, Aquatrak `CR` credits (small and large amounts),
  voided `0.00` and `0.00CR` memos, `LEAKAGE ADJ` programme memos, and memos for
  accounts that get no bill tonight
- programme memos that forgive more than half of a leak, up to all of it
- leak credits above half the usage charge, memos over 500.00, and bills that end
  up at zero or in credit
- balances that are past due, balances from bills issued in the last 20 days
  (not yet due), including large commercial balances falling due across the
  November change, balances under 5.00, and accounts on hold with or without an
  end date
- routes where nobody gets a late notice tonight
- bills above the REVIEW level
- a class whose REVIEW amount is empty, and zero consumption in that class
