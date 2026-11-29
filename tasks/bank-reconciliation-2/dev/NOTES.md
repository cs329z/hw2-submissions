# Development notes (not part of the task)

## Version 1

Every bank line carried our own reference (invoice number, check number or ACH id), so
matching a bank line to our entries was a lookup.

- Oracle 1, do-nothing (`nop`) 0, a differently written correct solution 1, nine wrong
  solutions 0.
- Trial run with Gemini 3.8 Flash and mini-SWE-agent, 2 attempts: both passed every
  check, in about 8 minutes. Too easy to measure anything.

## Version 2 (current)

- Bank deposit lines show only the bank's own deposit number. Our deposits are matched
  by amount and date: a deposit posts 0 to 3 days after our entry, and one bank deposit
  can combine any of our deposits from the same ledger date.
- October has a day with three deposits, two of them banked together. November has a
  day with four deposits, three of them banked together, and two deposits that take the
  full 3 days to post. November's wrong-amount entry moved from a deposit to a check,
  since a deposit without a reference cannot be paired with a bank line of a different
  amount.
- `make_data.py` now checks by brute force that every bank deposit has exactly one
  combination of our deposits that fits, so the answer key is the only correct answer.
- New wrong solutions: `wrong_pairs_only`, `wrong_whole_day_totals`,
  `wrong_two_day_window`. The first and the last pass October and fail only on November,
  which is the behavior the hidden month is there to catch.
- Results of `dev/run_checks.sh` are in `check_results.txt`.

Trial run with version 2, 2 attempts: both passed every check, in about 4 minutes. Still
too easy: Gemini implements a clearly written matching rule reliably, and October's
difference of 0 lets it check itself.

## Version 3

- The company also takes card payments. The ledger has one gross card-sales entry per
  day (`CARD-MMDD`). The processor pays each day out on the next bank business day;
  days paid out on the same business day form one payout, net of a 2.65% fee on the
  payout's gross total, rounded half up to the cent. POLICY.md lists the bank holidays
  (Columbus Day in October; Veterans Day and Thanksgiving in November), and the bank
  now posts only on business days.
- Card sales from the last days of a month are deposits in transit and are paid out
  next month together with that month's first days: September 30 in October's first
  payout, October 30 and 31 together with November 1.
- New output key `card_fees`; the adjusted book balance subtracts it.
- October has no payout whose fee is exactly half a cent. November has two: the Veterans
  Day payout (November 10 and 11, paid November 12) and the Thanksgiving weekend payout
  (November 27 to 29, paid November 30). There, rounding half to even (Python's
  `round()`, Decimal's default) differs from the stated half up.
- New wrong solutions: `wrong_card_fee_per_day` (fails October), `wrong_ignores_holidays`
  (fails October), `wrong_card_fee_half_even` and `wrong_card_fee_float_round` (both pass
  October and fail only November).

Trial runs with version 3, two runs of 2 attempts: all four passed every check, in 8 to
10 minutes. Gemini implements every written rule reliably, and whenever it slips,
October's difference moves away from 0 and tells it so.

## Version 4 (current)

The new cases are all written in POLICY.md, but a natural mistake on most of them leaves
both adjusted balances off by the same amount, so the difference stays 0 and October's
self-check cannot catch it. POLICY.md now says so explicitly.

- **Bank deposits that only work out together.** A bank deposit can fit more than one
  combination of our deposits; only one way of matching all of a month's deposits at
  once works. October has one such pair of lines, November two, built the opposite ways
  round. Taking the first fit line by line fails: fewest deposits first fails both
  months, earliest ledger date first fails October, most deposits first and latest
  ledger date first fail only November. Backtracking, or deciding the most constrained
  line first (`correct_alternative.py`), passes both.
- **Stale checks.** A check still open more than 60 days after it was written is
  reversed and listed under `stale_checks`. October has one (71 days). In November,
  check 1041 becomes stale at 63 days, while a check written October 1 is exactly 60 days
  old and is not stale.
- **A pricing notice.** `docs/spruce_pricing_notice.txt` raises the card fee to 2.75% for
  payouts from November 1, including November 2's payout of October 30 and 31's sales.
- **Duplicates of a card sales entry and of a VOID entry** in November. Duplicates come
  first, so neither changes a payout or cancels a check.
- New wrong solutions: the four greedy matchers, `wrong_no_stale_rule`,
  `wrong_stale_at_60_days`, `wrong_card_fee_ignores_notice`,
  `wrong_card_fee_rate_by_sales_date`, `wrong_card_sales_keep_duplicates`,
  `wrong_voids_before_duplicates`. Most of them leave the difference at 0.

Trial run with version 4, 2 attempts: both passed every check, in about 11 minutes.

First graded run (commit 133d39f) stopped after 1 of 5 attempts when the terminal session was interrupted; the verifier never ran on it. All five attempts were rerun together.
Second graded run was cut off during attempt 4 of 5 (the 3 finished attempts all passed); all five were rerun together.
Third graded run: attempt 5 (bank-reconciliation__ZdB5M6e) reached its verifier (output kept in dev/unrecorded_attempt/) but Harbor stopped before writing its result.json. The job was resumed with the same command, which kept the four finished attempts and ran one replacement attempt.
