# Month-end bank reconciliation rules

These are the rules the finance team uses to reconcile the company's general
ledger against the operating bank account's statement export. Every month's
files follow the same formats and the same rules.

Three parts of the process were never written down; they are marked
**UNWRITTEN** below. The team has applied them consistently, and
`/app/history/` contains three months they reconciled by hand (the input files
and the signed-off answer, `signed_off_matches.json`), so their practice can
be read off those months.

## Input files

All CSV files are UTF-8, comma-separated, with a header row. Fields that
contain commas are double-quoted (standard CSV quoting).

### `ledger.csv` (our books)

| column     | meaning |
|------------|---------|
| `entry_id` | unique id, e.g. `L-0042` |
| `date`     | `YYYY-MM-DD` |
| `payee`    | free text |
| `amount`   | decimal with a `.` decimal point, an optional leading `-`, and no thousands separators. Negative = money leaving the company, positive = money received. |
| `currency` | `USD` or `EUR` |
| `memo`     | free text, may be empty |

### `bank.csv` (statement export from the bank, a USD account)

| column        | meaning |
|---------------|---------|
| `txn_id`      | bank transaction id, e.g. `TX48213` |
| `posted`      | posting date (formats below) |
| `description` | free text |
| `amount`      | USD amount (formats below) |

### `rates.csv`

Columns `date,eur_usd`: one row per calendar day, giving how many USD one EUR
is worth on that day.

### `holidays.txt`

One `YYYY-MM-DD` date per line. Blank lines and lines starting with `#` are
ignored. These are days on which the bank does not post transactions.

## Rules

### R1. Bank amount formats

A bank amount always has exactly two decimal places and appears in one of
these forms (thousands separators `,` and the `$` sign are optional in every
form):

| form | example | value |
|------|---------|-------|
| plain | `1234.56`, `$1,234.56` | +1234.56 |
| leading minus | `-1234.56`, `-$1,234.56` | -1234.56 |
| parentheses | `(1,234.56)`, `($1,234.56)` | -1234.56 |
| `CR` suffix | `1,234.56 CR` | +1234.56 |
| `DR` suffix | `$1,234.56 DR` | -1234.56 |

### R2. Bank date formats

`YYYY-MM-DD`, `MM/DD/YYYY` (month first), or `DD-Mon-YYYY` where `Mon` is the
three-letter English month abbreviation (`Jan` ... `Dec`), e.g. `05-Mar-2026`.

### R3. Duplicate imports

The export sometimes contains the same transaction more than once. Rows with
the same `txn_id` are duplicates of each other: keep only the first one. A
`txn_id` appears at most once anywhere in the output.

### R4. USD value of a ledger entry

For a `USD` entry, its USD value is its `amount`. For a `EUR` entry, its USD
value is `amount × eur_usd`, using the rate on the ledger entry's `date`,
rounded to the nearest cent (halves round away from zero).

### R5. Amounts match

Two USD amounts match if they differ by at most $0.01.

### R6. Posting window — UNWRITTEN

A bank row can only be matched to a ledger entry if it is *within the window*
of that entry: posted on or after the ledger entry's date (a row posted on the
ledger date itself is within the window), and not too long after it. How long
"too long" is, and whether weekends and the dates in `holidays.txt` count
towards it, was never written down.

### R7. References

A reference is the text `INV-` followed by exactly five digits, e.g.
`INV-30417`. A ledger `memo` or a bank `description` contains at most one
reference.

### R8. Matching procedure

After removing duplicate bank rows (R3), match in four steps. A bank row can
be used in at most one match. Steps A and B only consider `USD` ledger entries;
`EUR` entries are matched in Step C.

**Step A: reference matches.** Go through the `USD` ledger entries whose memo
contains a reference, in ascending order of (`date`, `entry_id`). For each one,
let G be all not-yet-matched bank rows whose description contains the *same*
reference. If G is non-empty, every row in G is within the entry's window
(R6), and the sum of the amounts in G matches the entry's USD value (R5), then
the entry is matched to all rows in G. Otherwise nothing happens for that
entry in Step A.

**Step B: one-to-one matches.** Go through the `USD` ledger entries that are
still unmatched, in ascending order of (`date`, `entry_id`). The candidates for an
entry are the not-yet-matched bank rows whose amount matches its USD value
(R5) and that are within its window (R6); a bank row's own reference, if it
has one, does not matter in this step. If there are candidates, match the entry
to the candidate with the earliest posted date, breaking ties by the smallest
`txn_id` (plain string comparison).

**Step C: international wires.** `EUR` invoices are paid by international
wire, and the intermediary banks deduct their fees from the amount, so the bank
row is usually a little smaller than the invoice's USD value (R4). A bank row
is a *wire candidate* for a `EUR` entry if:

- the row is not yet matched and its description starts with `INTL WIRE`,
- the row is within the entry's window (R6),
- the row's amount has the same sign as the entry's USD value, and
- its *fee*, |USD value| − |row amount|, is at least $0.00 and no more than
  the largest fee the team accepts — **UNWRITTEN**.

Several `EUR` entries can share candidates. Each entry is matched to at most one
of its candidates and each row to at most one entry; **how the team decides
which wire goes with which invoice when several could is UNWRITTEN**.

**Step D.** Every ledger entry and bank row that is still unmatched is
reported as unmatched.

## Output

A JSON object with exactly these three keys:

```json
{
  "matches": [
    {"ledger_id": "L-0003", "bank_ids": ["TX10422", "TX77310"]}
  ],
  "unmatched_ledger": ["L-0019"],
  "unmatched_bank": ["TX55021"]
}
```

- `matches` is sorted by `ledger_id`, and each `bank_ids` list is sorted.
- `unmatched_ledger` and `unmatched_bank` are sorted.
- All ids are compared as plain strings.
