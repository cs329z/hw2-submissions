# Port the legacy electricity billing engine to Python

Our utility still computes bills with `/app/legacy/billcalc`, a compiled
program whose source code and tariff documentation were lost. Before the old
server is retired we need a Python replacement that behaves identically.

Write `/app/billcalc.py` so that, for every valid input record,

```bash
python3 /app/billcalc.py < records.csv
```

prints exactly the same bytes as

```bash
/app/legacy/billcalc < records.csv
```

You can run the legacy binary as often as you like, on any input you like, to
learn how it behaves. `/app/legacy/samples.csv` holds a few example records.

The binary is execute-only. You work as the unprivileged user `agent`, which
may run it but cannot read, copy, or disassemble it, so treat it as a black
box and recover its rules from its inputs and outputs.

## Input

The program reads records from standard input, one per line, and prints one
bill line per record, in order. A record has ten comma-separated fields with no
spaces:

```text
account,class,start,end,peak_kwh,offpeak_kwh,demand_kw,past_due_cents,days_late,flags
```

| Field | Valid values | Meaning |
|---|---|---|
| `account` | two uppercase letters followed by six digits | account number |
| `class` | `RES`, `COM`, or `IND` | residential, commercial, or industrial customer |
| `start` | `YYYY-MM-DD`, from `2019-01-01` | first day of the billing period |
| `end` | `YYYY-MM-DD`, up to `2026-12-31` | day after the last day of the period; the period has 1 to 95 days |
| `peak_kwh` | integer, 0 to 9999999 | energy used in peak hours |
| `offpeak_kwh` | integer, 0 to 9999999 | energy used in off-peak hours |
| `demand_kw` | integer, 0 to 99999 | highest metered demand in the period |
| `past_due_cents` | integer, 0 to 99999999 | unpaid balance from earlier bills, in cents |
| `days_late` | integer, 0 to 120 | how many days that balance is overdue |
| `flags` | `-`, or one or more distinct letters from `A`, `E`, `L`, `M`, `P`, in any order | `A` autopay, `E` electric-vehicle plan, `L` low-income program, `M` medical baseline, `P` paperless billing |

Every field can take any value in its range independently of the others. For
example, a `COM` record may carry the `E` flag, and `days_late` may be nonzero
when `past_due_cents` is zero.

## Output

Each bill line gives the account, the number of days billed, the charges for
the period after discounts, the tax, the late fee, and the total amount due,
all in dollars:

```text
BH048845 days=38 charges=26449.20 tax=2314.30 late=0.00 due=28763.50
```

## What we know about the tariff

The engine was written in C in the 1990s. Staff remember these features, but
not the exact rules, constants, or arithmetic:

- Rates depend on the customer class and on the season.
- The tariff was revised more than once between 2019 and 2026. A bill whose
  period spans a change of rates is prorated by days.
- Some classes pay different rates for different tiers of usage, and tier
  sizes depend on the length of the period.
- Peak-hour usage, metered demand, the daily customer charge, the flags, tax,
  and overdue balances each affect the bill.
- Bills must match the legacy output to the cent, including on very large
  accounts where the old program's arithmetic is visibly imprecise. Customers
  and the regulator have accepted those amounts, so we reproduce them as-is.

Everything else has to be recovered from the binary's behavior.

## Requirements

- `/app/billcalc.py` must be a single, self-contained Python 3.12 file that
  uses only the standard library. It must not start other processes or load
  native code, and it must not depend on any other file.
- The legacy binary and the rest of `/app/legacy` are deleted before grading.
- You only need to handle valid records as defined above.
- You have 40 minutes of wall-clock time, and you are stopped without warning
  when it runs out. Whatever is in `/app/billcalc.py` at that moment, or when
  you finish, is what gets graded. Save a first runnable version within the
  first 15 minutes, even if it is still wrong on many bills, and keep
  overwriting it as you improve it, rather than writing the file once at the
  end.

## Grading

Your program is run on 3,000 hidden valid records and each output line is
compared, byte for byte, with the legacy binary's output. The hidden records
are a mix of typical bills and bills chosen to sit near the boundaries of the
tariff's rules: periods that start, end, or straddle a date where rates change,
usage near tier limits, very short periods, zero or tiny usage, very large
customers, and so on.

The task is passed only if all 3,000 lines match. A port that is right for
most bills but wrong in rare cases fails, so test your program against the
legacy binary on many inputs of your own before you finish.
