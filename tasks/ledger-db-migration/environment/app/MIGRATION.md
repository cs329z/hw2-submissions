# Ledgerly v1 → v2 database migration spec

Ledgerly is a small invoicing product. The v1 database grew organically: it has
no foreign keys, stores money and timestamps as free-form text, and contains
years of data-entry inconsistencies. The v2 schema (`/app/schema_v2.sql`) is
strict. This document defines how to turn a v1 database into a v2 database.
Every rule is written out here, except payment allocation (2.9), which must
reproduce the legacy billing engine and is specified by that engine's recorded
output.

A production snapshot is at `/app/data/ledgerly_v1.db`. It is a sample: most
rules below apply to rows in it, but **some rules apply to no row of the
snapshot**. The migration will also be run against other v1 databases (same
schema, different rows, **without** the `legacy_*` tables), and those contain
every situation this document describes. Implement the rules, not the snapshot.

## Command-line contract

```
python3 /app/migrate.py <v1_db_path> <v2_db_path>
```

* `<v2_db_path>` does not exist beforehand. Create it, apply
  `/app/schema_v2.sql` verbatim, and fill it.
* Never modify the v1 database.
* Exit with status 0 on success. Use only the Python standard library (the
  `zoneinfo` time-zone database is installed).

## v1 schema (source)

```sql
customers     (id, name, email, created_at, timezone, status)
invoices      (id, customer_id, number, currency, issued_on, due_on, status, total)
invoice_lines (id, invoice_id, description, quantity, unit_price, discount_pct, tax_rate)
payments      (id, invoice_id, customer_id, currency, amount, received_at, method)
refunds       (id, payment_id, amount, refunded_at)
credit_notes  (id, invoice_id, amount, issued_on)
fx_rates      (id, currency, rate_date, rate)
```

The snapshot also contains two tables that the other v1 databases do not
have; see 2.9:

```sql
legacy_allocations (payment_id, invoice_id, amount_minor)
legacy_credits     (customer_id, currency, amount_minor)
```

All v1 columns except `id` are TEXT (or NULL) and may contain surrounding
whitespace; id-reference columns (`customer_id`, `invoice_id`, `payment_id`)
are integers or NULL. Row ids are preserved: every migrated customer, invoice,
line, payment, refund and credit note keeps its v1 `id` in v2.

## 1. Customers

**1.1 Status.** Compare `status` case-insensitively after trimming whitespace:

| v1 status              | v2 status                |
|------------------------|--------------------------|
| `active`               | `active`                 |
| `inactive`, `suspended`| `inactive`               |
| `deleted`              | *not migrated* (see 1.2) |

**1.2 Soft-deleted customers.** Customers whose status is `deleted` are not
migrated, and neither is anything that belongs to them (their invoices, those
invoices' lines, payments and credit notes, their unreferenced payments (2.6),
and the refunds of all those payments). Nothing is written to
`migration_issues` for these. A deleted customer row does not take part in
duplicate detection (1.5).

**1.3 Normalization.**
* `email`: trim, lowercase.
* `name`: trim, and collapse every run of internal whitespace to one space.
* `timezone`: trim. NULL or blank means `UTC`. Otherwise it is a valid IANA
  zone name.
* `created_at`: a timestamp (section 3) in the customer's own timezone, written
  to v2 in UTC.

**1.4 Timezone of a record.** A customer's `created_at`, and the `received_at`
of every payment that belongs to that customer row (through one of its
invoices, or directly as an unreferenced payment), and the `refunded_at` of
those payments' refunds, are interpreted in the timezone of *that v1 customer
row* (after 1.3), even if the customer is later merged into another one.

**1.5 Duplicate customers.** Two or more non-deleted customers with the same
normalized email are one real customer and become a single v2 customer:
* The **survivor** is the member with the earliest `created_at` instant. If
  several members share the earliest instant, the one with the lowest `id`
  wins.
* The v2 row uses the survivor's `id`, `name`, `timezone` and `created_at`.
* v2 `status` is `active` if any member is `active`, otherwise `inactive`.
* Everything that belongs to any member (invoices, payments) belongs to the
  survivor in v2.
* Each non-survivor writes an issue `('customer', <its id>, 'merged_duplicate')`.

## 2. Invoices, lines, payments, refunds and credit notes

**2.1 Orphans.** v1 has no foreign keys.
* An invoice whose `customer_id` is not the id of any v1 customer row is not
  migrated and writes `('invoice', <id>, 'orphan_customer')`.
* An invoice line whose `invoice_id` is not the id of any v1 invoice row is
  not migrated and writes `('invoice_line', <id>, 'orphan_invoice')`.
* A referenced payment (2.6) whose `invoice_id` is not the id of any v1
  invoice row is not migrated and writes `('payment', <id>, 'orphan_invoice')`.
* An unreferenced payment (2.6) whose `customer_id` is not the id of any v1
  customer row is not migrated and writes `('payment', <id>, 'orphan_customer')`.
* Lines, payments and credit notes that belong to a v1 invoice which exists
  but is not migrated (orphan invoice, or deleted customer) are dropped
  silently. Refunds and credit notes have their own orphan rules (2.7, 2.8).

**2.2 Invoice fields.**
* `currency`: trim, uppercase. One of the currencies in 2.3.
* `number`: take the digits in the v1 value and write `INV-` followed by
  that number zero-padded to 6 digits. `inv-42`, `#42`, `INV 000042` and `42`
  all become `INV-000042`.
* `issued_on`: a date (section 3), written as `YYYY-MM-DD`.
* `due_on`: written as `YYYY-MM-DD`. The v1 value is either a date (section 3)
  or a payment term, compared case-insensitively after trimming:
  * `NET` followed by a whole number of days, with or without spaces between
    them (`NET 30`, `net45`): `issued_on` plus that many days.
  * `EOM`: the last day of the calendar month of `issued_on`.
  * NULL or blank: the same as `NET 30`.

**2.3 Money.** See section 4 for parsing. All v2 money columns are integers
in the currency's **minor unit**:

| Currency           | Minor units per major unit |
|--------------------|----------------------------|
| USD, EUR, GBP      | 100                        |
| JPY                | 1 (no minor unit)          |
| KWD, BHD           | 1000                       |

So `$1,234.50` is `123450`, `¥1,200` is `1200` and `KWD 1.250` is `1250`.

**2.4 Line amounts.** For each migrated line:

```
amount = quantity × unit_price × (100 − discount_pct) / 100
```

computed **exactly**, then rounded **once** to the invoice currency's minor
unit, rounding halves **away from zero**. `discount_pct` is a decimal
percentage; NULL or blank means 0.

`tax_rate` is the line's tax as a percentage with at most two decimals,
optionally followed by `%` (`20`, `7.5%`, `19.25%`); NULL or blank means 0. v2 `tax_rate_bp` is that percentage in basis points
(hundredths of a percent): `7.5%` is `750`, `20` is `2000`.

**2.5 Invoice totals.**
* `subtotal_minor` is the sum of the invoice's migrated line amounts (0 if it
  has none).
* `tax_minor`: group the invoice's migrated lines by tax rate. For each group,
  its tax is the sum of its line amounts (in minor units) times the rate,
  computed exactly and rounded **once per group** to a whole minor unit, halves
  away from zero. `tax_minor` is the sum of the groups' taxes. (Not rounded per
  line, and not once for the whole invoice.)
* `total_minor` = `subtotal_minor` + `tax_minor`.

The v1 `total` column is not used for any v2 value. If the v1 `total`,
converted to minor units, differs from `total_minor`, write
`('invoice', <id>, 'total_mismatch')`.

**2.6 Payments.** A payment is **referenced** if its `invoice_id` is not NULL
or blank, and **unreferenced** (a bank transfer that arrived without
remittance information) otherwise.

* A referenced payment belongs to its invoice's customer, and its currency is
  the invoice's currency; its `customer_id` and `currency` columns are ignored.
* An unreferenced payment belongs to the v1 customer `customer_id`, and its
  currency is its `currency` column (trim, uppercase).

v2 fields:
* `customer_id`: the v2 customer the payment belongs to (after merging, 1.5).
* `invoice_id`: the referenced invoice's id, or NULL for an unreferenced
  payment.
* `currency`, `amount_minor`: the payment's currency and amount in minor units.
* `refunded_minor`: the sum of the payment's migrated refunds (2.7), 0 if none.
* `received_at`: a timestamp (section 3), interpreted per 1.4 and written in
  UTC.
* `method`, compared case-insensitively after trimming:

  | v1 method                                  | v2 method |
  |--------------------------------------------|-----------|
  | `card`, `credit card`, `visa`, `mastercard`| `card`    |
  | `ach`, `bank transfer`                     | `ach`     |
  | `wire`                                     | `wire`    |
  | `check`, `cheque`                          | `check`   |

**Duplicate payments.** Payment webhooks were sometimes recorded twice. Two
otherwise-migratable payments are duplicates if they have the same
`amount_minor`, the same `received_at` instant, and the same target: for
referenced payments the same `invoice_id`; for unreferenced payments the same
v2 customer and currency. A referenced payment is never a duplicate of an
unreferenced one, and `method` is ignored. Keep the one with the lowest `id`;
each other one is not migrated and writes `('payment', <id>, 'duplicate')`.

**2.7 Refunds.** A refund returns money from one payment (`payment_id`) to the
customer. Its `amount` is in the payment's currency, and its `refunded_at` is a
timestamp (section 3) interpreted in the timezone 1.4 assigns to the payment it
names.
* A refund whose `payment_id` is not the id of any v1 payment row is not
  migrated and writes `('refund', <id>, 'orphan_payment')`.
* A refund of a payment that was dropped as a duplicate (2.6) is moved to the
  payment that was kept: in v2 its `payment_id` is the kept payment's id.
* A refund of any other payment that is not migrated is dropped silently.
* Then, for each migrated payment, take its refunds (including moved ones) in
  order of `refunded_at` instant, then refund `id`. A refund is migrated only if
  it, together with the payment's refunds already migrated, does not exceed the
  payment's `amount_minor`; otherwise it is not migrated and writes
  `('refund', <id>, 'exceeds_payment')`, and the next refund is considered.

v2 `refunds` has the refund's `id`, `payment_id` (as above), `amount_minor`,
and `refunded_at` in UTC.

**2.8 Credit notes.** A credit note reduces what a customer owes on one
invoice (`invoice_id`). Its `amount` is in the invoice's currency and may be
written as a negative number; the credit note's amount is its absolute value.
`issued_on` is a date (section 3).
* A credit note whose `invoice_id` is not the id of any v1 invoice row is not
  migrated and writes `('credit_note', <id>, 'orphan_invoice')`.
* A credit note on a migrated invoice that is `void` (2.10) is not migrated
  and writes `('credit_note', <id>, 'void_invoice')`.

v2 `credit_notes` has the credit note's `id`, `invoice_id`, the invoice's v2
`customer_id` and `currency`, `amount_minor`, and `issued_on`.

An invoice's `credited_minor` is the sum of its migrated credit notes, but at
most its `total_minor`. If the credit notes add up to more than `total_minor`,
the difference becomes customer credit (it is added to `customer_credits` for
the invoice's v2 customer and currency) and the invoice writes
`('invoice', <id>, 'over_credited')`. Credit notes take effect regardless of
their date.

**2.9 Payment allocation.** v2 records how every migrated payment was applied
to invoices (`payment_allocations`) and what money was left over as customer
credit (`customer_credits`). This must reproduce **exactly** what Ledgerly's
legacy billing engine does. The engine's source code has been lost. Before the
migration, the finance team ran it once over the snapshot's data, already
cleaned by every other rule in this document, and saved its output in the
snapshot:

* `legacy_allocations`: one row per `(payment_id, invoice_id)` pair with the
  amount (> 0) the engine applied from that payment to that invoice. Ids are
  v2 ids.
* `legacy_credits`: one row per `(customer_id, currency)` with the customer's
  credit (> 0) by v2 customer id: what the engine left unallocated plus any
  excess credit-note amounts (2.8).

**Hand edits.** After the engine ran, the finance team corrected the saved
output by hand for a few customers, about 3% of the customer–currency pairs
that have payments, and did not mark which. Each edit either moved money that
the engine had applied to one invoice to another invoice of the same customer
and currency, or applied part of a customer's credit to one of their invoices.
Edits are not part of the engine and must not be reproduced: your migration
must compute what the engine computed. So for the snapshot, your
`payment_allocations` and `customer_credits` equal `legacy_allocations` and
`legacy_credits` except for those few hand-edited customer–currency pairs.

Your migration must compute allocations itself, because the other databases
have no `legacy_*` tables; reading them from the input is not a solution. What
is known about the engine:

* It is deterministic, and it applies the same rules to every customer and
  every database. Every rule it has shows up in several customers whose output
  was not edited.
* It only applies a payment to invoices of the v2 customer the payment belongs
  to and in the payment's currency (2.6).
* It works with each payment's amount net of refunds (`amount_minor` −
  `refunded_minor`), and it never applies more to an invoice than what credit
  notes left open on it (`total_minor` − `credited_minor`).
* Money it does not apply to any invoice becomes credit.
* Its rules depend only on the migrated v2 data: the payments (whether they
  are referenced, their net amounts, currencies, `received_at` instants and
  ids) and the invoices (their open amounts, currencies, statuses, dates and
  ids). It also knows each payment's **local calendar date**: the date of its
  `received_at` in the timezone that 1.4 assigns to that payment. It never
  looks at the current date.

Everything else about how it decides (which payments go to which invoices,
in what order, in what amounts, and what happens in the cases the snapshot
shows) has to be determined from the recorded output.

**2.10 Invoice status and paid amount.**
* `paid_minor` is the sum of the invoice's `payment_allocations` amounts (0 if
  none).
* If the v1 `status` is `void` (case-insensitive, trimmed), the v2 status is
  `void`.
* Otherwise the v2 status is `paid` if `paid_minor` + `credited_minor` equals
  `total_minor`, else `open`. All other v1 status values (`paid`, `overdue`,
  `draft`, …) are ignored.

**2.11 Reporting currency.** `total_usd_minor` is the invoice's `total_minor`
in US cents:
* For a USD invoice it equals `total_minor`.
* Otherwise use the `fx_rates` row whose `currency` (trimmed, uppercase) is the
  invoice's currency and whose `rate_date` (a date, section 3) is the latest one
  on or before the invoice's `issued_on`; if several rows have that currency
  and date, the one with the highest `id`. `rate` is a decimal number: the
  value in US dollars of one major unit of the currency. Then
  `total_usd_minor` = `total_minor` ÷ (minor units per major unit) × `rate` ×
  100, computed exactly and rounded once, halves away from zero.
* If there is no such row, `total_usd_minor` is NULL and the invoice writes
  `('invoice', <id>, 'missing_fx_rate')`.

## Performance

The migration runs in a maintenance window. The full production database is
about 100 times the snapshot (roughly 30,000 customers, 75,000 invoices,
180,000 invoice lines, 80,000 payments and some thousands of refunds and credit
notes, with the same mix of data problems). `migrate.py` must migrate a
database of that size, correctly, in **under 60 seconds** on a single CPU
core. A straightforward implementation that does a bounded amount of work per
row takes a few seconds; anything that rescans whole tables for every
customer, invoice or payment will not finish in time.

## 3. Dates and timestamps

**Dates** (`issued_on`, `due_on`, credit note `issued_on`, `rate_date`) come in
three formats and have no timezone:
* `2023-04-05`
* `04/05/2023` (always month/day/year)
* `5 Apr 2023` or `05 Apr 2023` (English month abbreviations)

**Timestamps** (`created_at`, `received_at`, `refunded_at`) come in these
formats:

| Example                       | Meaning                                    |
|-------------------------------|--------------------------------------------|
| `2023-04-05 13:22:10`         | local time in the record's timezone        |
| `2023-04-05T13:22:10`         | local time in the record's timezone        |
| `04/05/2023 13:22`            | local time (seconds are 00), month/day/year |
| `04/05/2023 01:22 PM`         | local time, 12-hour clock (see below)      |
| `2023-04-05T13:22:10Z`        | UTC                                        |
| `2023-04-05T13:22:10+02:00`   | explicit UTC offset                        |
| `2023-04-05T13:22:10+0200`    | explicit UTC offset                        |
| `1680700930`                  | Unix epoch seconds (UTC)                   |

* 12-hour clock: `AM`/`PM` (any case) after the minutes. `12:xx AM` is
  `00:xx`, `12:xx PM` is `12:xx`, and `01`–`11 PM` add 12 hours.
* The four forms with seconds (`YYYY-MM-DD` followed by a space or `T`) may
  have fractional seconds after the seconds (`2023-04-05T13:22:10.75Z`,
  `2023-04-05 13:22:10.5`). Fractional seconds are discarded: truncate to the
  whole second, never round.

A local time that is ambiguous (it occurs twice when clocks fall back) or
nonexistent (it is skipped when clocks spring forward) is interpreted using
the UTC offset that was in effect immediately **before** that transition.

All v2 timestamps are UTC, formatted `YYYY-MM-DDTHH:MM:SSZ`.

## 4. Money strings

v1 money values (`unit_price`, `total`, and the `amount` of payments, refunds
and credit notes) may contain a currency symbol (`$`, `€`, `£`, `¥`) or ISO
code (`USD`, `EUR`, `GBP`, `JPY`, `KWD`, `BHD`) before or after the number,
spaces, and a leading `-` (only credit notes are ever negative). What is left
is a decimal number with a decimal separator and optional thousands
separators:

* Normally `.` is the decimal separator and `,` separates thousands:
  `$1,234.50`, `1234.5 USD`, `EUR 99.90`, `¥1,200`, `0.125`, `1.250 KWD`.
* The number is in **European notation**, where `,` is the decimal separator
  and `.` separates thousands, if a `,` is followed by exactly one or two
  digits and then the end of the number, or if a `.` appears anywhere before
  its last `,`: `1.234,50 €` is 1234.50, `12,5 EUR` is 12.5, `-25,00` is −25.
  Otherwise `,` is a thousands separator: `1,234` is 1234 and `12,000` is
  12000.

A `total`, or an `amount` of a payment, refund or credit note, with more
decimal places than the currency's minor unit is rounded half away from zero.

## 5. Migration issues

The `migration_issues` table records exactly the rows described above, one row
per `(entity, entity_id, code)`. A row that is not migrated writes only the
issue of the rule that drops it. The only valid combinations are:

| entity         | code               | rule |
|----------------|--------------------|------|
| `customer`     | `merged_duplicate` | 1.5  |
| `invoice`      | `orphan_customer`  | 2.1  |
| `invoice`      | `total_mismatch`   | 2.5  |
| `invoice`      | `over_credited`    | 2.8  |
| `invoice`      | `missing_fx_rate`  | 2.11 |
| `invoice_line` | `orphan_invoice`   | 2.1  |
| `payment`      | `orphan_invoice`   | 2.1  |
| `payment`      | `orphan_customer`  | 2.1  |
| `payment`      | `duplicate`        | 2.6  |
| `refund`       | `orphan_payment`   | 2.7  |
| `refund`       | `exceeds_payment`  | 2.7  |
| `credit_note`  | `orphan_invoice`   | 2.8  |
| `credit_note`  | `void_invoice`     | 2.8  |
