# Build drug exposure eras from pharmacy claims

Our research team needs continuous **drug exposure eras** (in the style of the
OMOP Common Data Model `DRUG_ERA` table) built from raw pharmacy claims, adjusted
for hospital stays. The data is in the SQLite database
`/app/pharmacy.db`, and a production-scale extract is in
`/app/pharmacy_large.db`.

Write a single SQLite `SELECT` query (CTEs such as `WITH RECURSIVE` are fine)
and save it to **`/app/drug_eras.sql`**. We will run this query unchanged on
other databases with the same schema, so it must compute the answer from the
tables. Do not hard-code patients, products or dates.

The query will run in production on claims extracts of about 40,000 patients
and 550,000 records, so it must be fast as well as correct.
`/app/pharmacy_large.db` is an extract of that size (no expected output is
provided for it). Our reference query finishes on it in about 10 seconds in
this environment. **Your query must finish within 4 times the runtime of our
reference query on the same machine** (about 40 seconds here). A query that is
correct but too slow fails the production-scale check.

## Time budget

You have **15 minutes** in total, so solving the task concisely is part of the
job. Plan before you explore, avoid long experiments, and save a working
version of `/app/drug_eras.sql` early, overwriting it as you improve it. Only
the file that exists when time runs out is graded.

## Tables

`drug_fills`, one row per pharmacy claim record:

| column | type | meaning |
|---|---|---|
| `fill_id` | INTEGER | record id from the pharmacy feed |
| `patient_id` | INTEGER | patient |
| `product_name` | TEXT | dispensed product |
| `fill_date` | TEXT | date the fill was dispensed |
| `days_supply` | INTEGER | number of days the fill is meant to last |
| `quantity` | REAL | units dispensed (not needed for this task) |
| `rx_number` | TEXT | prescription number, shared by all refills of one prescription; each prescription number is for a single product |
| `claim_status` | TEXT | `PAID` or `REVERSED` |

`product_ingredients` maps each product to its active ingredient(s). A
combination product has one row per ingredient.

`inpatient_stays` has one row per hospital stay: `stay_id`, `patient_id`,
`admit_date` and `discharge_date` (both `YYYY-MM-DD`).

## Rules

**Cleaning**

1. Ignore records whose `days_supply` is `NULL` or not positive.
2. Product names in `drug_fills` may differ from `product_ingredients` in
   letter case and leading or trailing spaces. Match them case-insensitively
   after trimming spaces.
3. `fill_date` is `YYYY-MM-DD`, sometimes followed by a time of day
   (`YYYY-MM-DD HH:MM:SS`). Only the calendar date matters.
4. The feed sometimes sends the same record more than once. Records with the
   same `patient_id`, product (after rule 2), calendar date (after rule 3),
   `days_supply`, `rx_number` and `claim_status` are one record. Records that
   differ in any of these (for example, two different products on the same
   day) are separate records.
5. A `REVERSED` record cancels the `PAID` fill with the same `patient_id`,
   `rx_number`, calendar date and `days_supply`. A cancelled fill is ignored.
   `REVERSED` records are never fills themselves. Other refills of the same
   prescription are not affected.
6. Ignore fills whose product has no row in `product_ingredients`.

**Building eras** (for each `patient_id` and ingredient separately)

7. Eras are built per **ingredient**, not per product. A fill of a
   combination product counts as a fill of each of its ingredients.
8. Walk forward one calendar day at a time from the patient's first fill of
   the ingredient, keeping a running supply on hand (starting at 0). On each day:
   1. Add the `days_supply` of every fill dispensed that day. If the supply on
      hand is then more than **90 days**, reduce it to 90. The excess is
      discarded (patients may not stockpile more than 90 days).
   2. If the patient is inpatient that day (rule 9), no supply is used, and
      the day is neither covered nor uncovered.
   3. Otherwise, if the supply on hand is positive, use one day of it. The day is
      **covered**.
   4. Otherwise the day is **uncovered**.

   A fill joins the current era unless the supply on hand had run out and
   the number of uncovered days since the era's last covered day is greater
   than the **grace window**. In that case the current era ends and the fill
   starts a new era. The grace window is the larger of 30 days and half of
   `S`, rounded down, where `S` is the total `days_supply` dispensed on the
   era's most recent fill day (summed over that day's fills, before the
   90-day cap). For example, after a 90-day fill the grace window is 45 days,
   and a gap of exactly 45 uncovered days still joins. The walk ends when
   there are no more fills and the supply on hand is 0.
9. A patient is inpatient on every day from `admit_date` through
   `discharge_date`, inclusive. Stays may overlap or touch. A day is inpatient
   if it falls within any of the patient's stays. Hospital stays apply to
   all of the patient's ingredients.

## Output

One row per era with exactly these columns, in this order:

| column | meaning |
|---|---|
| `patient_id` | patient |
| `ingredient` | ingredient name, as written in `product_ingredients` |
| `era_start` | fill date of the era's first fill, `YYYY-MM-DD` |
| `era_end` | the era's last covered day, `YYYY-MM-DD` |
| `total_days_supplied` | sum of `days_supply` over the era's fills (including any supply discarded by the 90-day cap) |
| `gap_days` | number of uncovered days between `era_start` and `era_end` |

Row order does not matter.

## Example

Patient 1 has three metformin fills: 2025-01-01 (30 days), 2025-01-25
(30 days) and 2025-03-20 (30 days), and no hospital stays. The first fill covers
Jan 1 to Jan 30. The second arrives while supply is left over, so it extends
coverage through Mar 1. Mar 2 to Mar 19 are 18 uncovered days, which is within
the 30-day grace window, so the third fill joins the era and covers Mar 20 to Apr 18. The result is
one row: `1, metformin, 2025-01-01, 2025-04-18, 90, 18`.

If patient 1 had also been inpatient from 2025-01-10 to 2025-01-14, those 5
days would use no supply. The first two fills would then cover through Mar 6,
leaving 13 uncovered days (Mar 7 to Mar 19) before the third fill, and the row
would be `1, metformin, 2025-01-01, 2025-04-18, 90, 13`.

`/app/examples/expected_eras_sample.csv` lists the correct output for a few
patients in `/app/pharmacy.db`, which you can use to check your query.
