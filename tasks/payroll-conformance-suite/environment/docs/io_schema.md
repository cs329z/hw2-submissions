# Input and output format

## Python interface

    from paycalc import compute
    result = compute(timecard)

`compute` takes one timecard (a `dict` with the fields below) and returns one result (a
`dict` with the fields of the "Result" section). `/app/paycalc.py` is the engine currently
in production.

## Timecard (input)

One timecard is one employee in one pay week.

```json
{
  "id": "TC-0001",
  "week_start": "2031-03-03",
  "base_rate_cents": 2640,
  "rate_change": null,
  "schedule": "standard",
  "holidays": ["2031-03-05"],
  "shifts": [
    {"in": "2031-03-03T06:58", "out": "2031-03-03T15:34", "call_in": false, "meal_waiver": false, "training": false}
  ]
}
```

| Field | Meaning |
|---|---|
| `id` | String, unique within the file. |
| `week_start` | The Monday on which the pay week begins, `YYYY-MM-DD`. |
| `base_rate_cents` | Hourly base rate in cents at the beginning of the pay week. Integer, a multiple of 8. |
| `rate_change` | `null`, or an object `{"effective": "YYYY-MM-DD", "base_rate_cents": N}` giving the new base rate and the date from which it applies (rule 1.3). |
| `schedule` | `"standard"` or `"compressed"`. |
| `holidays` | Dates (`YYYY-MM-DD`) of the holidays in this pay week. May be empty. |
| `shifts` | The shifts of the week. May be empty. |
| `shifts[].in`, `shifts[].out` | Raw clock punches, `YYYY-MM-DDTHH:MM`, 24-hour clock. |
| `shifts[].call_in` | Boolean. True if the shift is a call-in. |
| `shifts[].meal_waiver` | Boolean. True if a meal waiver is recorded for the shift. |
| `shifts[].training` | Boolean. True if the shift is a training shift. |

A timecard is *valid* when all of the following hold. The policy defines a result only
for valid timecards:

- All five shift fields and `rate_change` are always present.
- If `rate_change` is not `null`, its `effective` date is one of the days Tuesday to Sunday
  of the pay week and its `base_rate_cents` is a multiple of 8. There is at most one rate
  change per pay week.
- Every raw punch lies between Monday 00:00 and Sunday 23:59 of the pay week, inclusive.
- In each shift the raw `out` is at least 1 minute and at most 16 hours after the raw `in`.
- Shifts are listed in chronological order and do not overlap. The raw `in` of a shift is
  at least 45 minutes after the raw `out` of the shift listed before it.
- Every date in `holidays` is one of the seven days of the pay week, with no duplicates.

## Result (output)

The result of the timecard shown above:

```json
{
  "id": "TC-0001",
  "paid_minutes": 480,
  "meal_break_minutes": 30,
  "minutes_at_1_0": 480,
  "minutes_at_1_5": 0,
  "minutes_at_2_0": 0,
  "minutes_at_2_5": 0,
  "night_rate_minutes": 0,
  "weekend_rate_minutes": 0,
  "short_rest_minutes": 0,
  "worked_pay_cents": 21120,
  "call_in_topup_cents": 0,
  "split_shift_premium_cents": 0,
  "short_rest_premium_cents": 0,
  "holiday_allowance_cents": 21120,
  "gross_cents": 42240
}
```

All values except `id` are JSON integers.

| Field | Meaning |
|---|---|
| `id` | Copied from the timecard. |
| `paid_minutes` | Total paid minutes of the week (rule 3.4). |
| `meal_break_minutes` | Total meal break minutes deducted in the week (section 3). |
| `minutes_at_1_0`, `minutes_at_1_5`, `minutes_at_2_0`, `minutes_at_2_5` | Paid minutes by the multiplier finally used to pay them, that is after rules 4.4, 5.3 and 8.3. The four values add up to `paid_minutes`. |
| `night_rate_minutes` | Paid minutes whose hourly rate includes the 240 cents of rule 6.3. |
| `weekend_rate_minutes` | Paid minutes whose hourly rate includes the 160 cents of rule 6.4. |
| `short_rest_minutes` | Number of short-rest minutes (rule 10.2). |
| `worked_pay_cents` | Worked pay (section 7). |
| `call_in_topup_cents` | Sum of all call-in top-ups (section 8). |
| `split_shift_premium_cents` | Sum of all split-shift premiums (section 9). |
| `short_rest_premium_cents` | Sum of all short-rest premiums (section 10). |
| `holiday_allowance_cents` | Sum of all holiday allowances (rule 5.4). |
| `gross_cents` | Gross pay (rule 11.2). |

## Timecards that are not valid

The policy says nothing about timecards that break the guarantees above (for example
overlapping shifts or a punch outside the pay week). Every engine rejects such a timecard
with a `ValueError`; what the message says is not specified.
