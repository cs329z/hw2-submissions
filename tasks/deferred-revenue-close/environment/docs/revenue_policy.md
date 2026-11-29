# Quillmoor Software: Revenue Recognition Policy for the Monthly Close

This policy defines every number in the monthly close. It applies to every close month. Each example is normative: for the inputs
shown, the close must produce exactly the numbers shown. Input files are described in `data_dictionary.md`; output files in
`output_format.md`.

## 1. Billing events

1.1. The only source of billing activity is the payment processor's webhook log, `events.jsonl`.

1.2. Event types:
- `charge.succeeded` is a billing: cash received for an invoice.
- `refund.succeeded` is a refund of part or all of a charge.
- `dispute.lost` is a chargeback the company lost. It is treated exactly like a refund of its own `amount_minor`, dated by the
  `dispute.lost` event.
- `credit_note.issued` is a credit for part of one invoice line (rule 9).
- `service.extended` extends the service period of one invoice line (rule 11). It has no amount.
- All other types (`charge.failed`, `dispute.created`, `dispute.won`, `invoice.finalized`) have no accounting effect.

1.3. Events with `livemode` equal to `false` are test transactions. Ignore them entirely, and drop them before applying rule 1.4.

1.4. The processor retries webhook deliveries. A retry has a new `event_id` but the same `idempotency_key` as the original. Count
each `idempotency_key` once, using its earliest delivery (smallest `occurred_at`, then smallest `event_id`). Events with different
idempotency keys are different transactions, even if all their other fields are equal.
Example: `evt_a` (key `ik_1`, charge of 5000 USD minor units) and `evt_b` (key `ik_1`, the same charge, three minutes later) are
one charge of 50.00 USD. `evt_c` (key `ik_2`, 5000 USD minor units, same invoice) is a second charge.

1.5. Apply the counted events in order of `occurred_at`, then `event_id`. When a rule refers to the state of a line on date d
(its service end in force, its remaining cents, earlier credit notes), it means the state just before the event, after every
earlier event, including earlier events on the same date.

## 2. Dates and time zone

2.1. Every date in the close is a calendar date in the `America/Los_Angeles` time zone, observing daylight saving time. Convert an
event's `occurred_at` (UTC) to that zone and take the calendar date.
Example: `2026-10-15T03:00:00Z` is 2026-10-14 20:00 in Los Angeles, so its date is 2026-10-14.

2.2. Close month M contains the dates from the first to the last calendar day of M.

2.3. `service_start` and `service_end` in `invoices.csv` are already calendar dates. Use them as given.

## 3. Currency conversion

3.1. `amount_minor` is an integer in the currency's minor unit. Decimal places by currency: USD 2, EUR 2, JPY 0, KWD 3.

3.2. Convert each charge and each refund to US cents separately, at the rate for its own date (rule 2.1) and currency in
`fx_rates.csv`:

    usd_cents = round_half_even(amount_minor / 10^decimals × usd_per_unit × 100)

Use exact decimal arithmetic and round only this final value.
Examples:
- JPY 12000 at 0.006512 → 7814 cents.
- KWD 25250 at 3.254100 → 8217 cents.
- EUR 4999 at 1.082300 → 5410 cents.
- EUR 1010 at 1.250000 → 1262.5, which rounds half to even → 1262 cents.

## 4. Allocation across invoice lines

4.1. A charge pays for every line of its invoice. Allocate the charge's US cents across the invoice's lines in proportion to each
line's weight, where weight = standalone price × `quantity`, using the standalone price in effect on the charge's date (rule 10).

4.2. Use the largest-remainder method:
1. Give each line the floor of its exact share.
2. Give the leftover cents, one cent at a time, to the lines in descending order of the fractional part of their exact share.
3. Break ties by `line_id`, ascending string order.

Examples:
- 35000 with weights 30000 and 7500 → 28000 and 7000.
- 10000 with weights 1999, 2999 and 4999 → 2000, 3000 and 5000.
- 10000 with three equal weights on lines L1, L2 and L3 → 3334, 3333 and 3333.

4.3. Allocate each refund across the same invoice's lines with the same method, using the standalone prices in effect on the
refund's own date (rule 10).

## 5. Recognition schedule

5.1. For a `ratable` SKU, a line's allocated charge is recognised evenly over every day from `service_start` to the line's
service end, both inclusive. The service end is `service_end` unless the line has been extended (rule 11). With N days and T
cents, every day gets floor(T / N) cents, and the first (T mod N) days get one more cent.
Example: 10000 cents over 2026-10-17 to 2026-11-15 (30 days) gives 334 cents on each day from Oct 17 to Oct 26 and 333 cents on
each day from Oct 27 to Nov 15. October recognises 5005 cents, and 4995 cents are still deferred at the end of October.

5.2. For a `point_in_time` SKU, the line's allocated charge is recognised in full on `service_start`.

5.3. If an invoice has more than one charge, allocate and schedule each charge separately over the same service period. A
charge dated after `service_start` is scheduled the same way, with a catch-up (rule 12).

## 6. Refunds and cancellations

6.1. A refund (or lost dispute) dated d cancels the remaining service of its invoice. Recognition for the invoice's lines continues
through d and stops after d.

6.2. For each line of the invoice:
- remaining = the cents scheduled after d, across all of the invoice's charges;
- line_refund = the line's share of the refund (rule 4.3).

In the month containing d, the line's recognised revenue changes by remaining − line_refund. When positive, this is breakage (the
unrefunded remainder is recognised at once); when negative, it reverses revenue.

6.3. The line's deferred revenue falls by remaining. In the rollforward this appears as `refunds` = line_refund, plus
remaining − line_refund included in `recognized`.

6.4. A later refund on an invoice that is already cancelled has remaining = 0, so it reduces revenue by its full amount in its month.

Example: the line in 5.1 (10000 cents) receives a 2000-cent refund dated 2026-10-31. Then:
- remaining is 4995;
- October recognised revenue for the line is 5005 + (4995 − 2000) = 8000;
- October refunds are 2000;
- the line's deferred balance at the end of October is 0.

## 7. Attribution

7.1. Each invoice belongs to the region given in `invoices.csv` (`NA`, `EU`, `JP` or `ME`). Each line belongs to the `product_line`
of its SKU in `catalog.csv` (`core`, `addon` or `services`).

7.2. Billings are dated by their charge date, refunds by their refund date, and recognition by its schedule date (rules 2, 5 and 6).

## 8. The close for month M

8.1. Recognised revenue for each (product_line, region) is the sum of rule 5 amounts (after any rule 9 reductions and rule 11
moves) dated in M, plus the rule 6.2, rule 9.3 and rule 12.2 amounts dated in M.

8.2. The deferred revenue rollforward for each product_line:
- `opening` is the closing balance at the end of the previous month, computed from all history;
- `billings` is the allocated charges dated in M;
- `recognized` is rule 8.1 summed over regions;
- `refunds` is the allocated refunds dated in M;
- `credits` is the credit notes dated in M (rule 9);
- `closing` = opening + billings − recognized − refunds − credits.

The closing balance also equals the cents scheduled after M for lines that have not been cancelled as of the end of M.

## 9. Credit notes

9.1. A `credit_note.issued` event credits one invoice line, named by its `line_id`, by its amount C. Convert C to US cents under
rule 3 at the rate for its own date d. A credit note does not cancel service and is not allocated across lines.

9.2. Let remaining be the line's cents scheduled after d, across all of its charges (after any earlier credit note, extension or
cancellation). The reduction is R = min(C, remaining), and the line keeps K = remaining − R cents after d: remove remaining from
those days and spread K evenly over the line's service days after d (for a `ratable` SKU, the days from the later of d + 1 and
`service_start` to the line's service end in force on d; for a `point_in_time` SKU, its `service_start` if that is after d). As
in rule 5.1, with n such days every day gets floor(K / n) cents and the first (K mod n) days get one more cent. Cents scheduled
on or before d do not change.

9.3. If C is larger than R, the difference C − R reduces the line's recognised revenue on d.

9.4. In the rollforward, the credit note appears as `credits` = C in the month containing d. A later refund or lost dispute on
the invoice (rule 6) cancels what then remains, after the reduction.

Examples, for the line in 5.1 (10000 cents over 2026-10-17 to 2026-11-15):
- A 1000-cent credit note dated 2026-10-31: remaining is 4995, so R = 1000 and K = 3995, spread over Nov 1 to Nov 15 (15 days):
  Nov 1 to Nov 5 get 267 cents each and Nov 6 to Nov 15 get 266. October: recognised 5005, credits 1000, closing deferred 3995.
  November recognises 3995.
- A 6000-cent credit note dated 2026-10-31 instead: R = 4995, K = 0 and the 1005 excess reduces October. October: recognised 4000,
  credits 6000, closing deferred 0.
- The 1000-cent credit note above, then a 500-cent refund dated 2026-11-05: remaining after Nov 5 is 2660 (10 days of 266), so
  the breakage is 2660 − 500 = 2160, and November recognises 1335 (Nov 1 to Nov 5) + 2160 = 3495.

## 10. Standalone prices over time

10.1. `catalog.csv` lists each SKU's standalone price with the date it takes effect (`valid_from`). The price in effect on date d
is the one with the latest `valid_from` on or before d. A SKU's `product_line` and `recognition` never change.

10.2. Allocation (rules 4.1 and 4.3) uses the prices in effect on the date of the charge or refund being allocated, so a refund can
be split differently from the charge it refunds.
Example: a `core_monthly` line (4900) and a 2-seat `addon_seat` line, with the seat price 1500 until 2026-06-30 and 1700 from
2026-07-01. A 7800-cent charge dated 2026-06-20 uses weights 4900 and 3000 → 4838 and 2962. A 3900-cent refund dated 2026-07-02
uses weights 4900 and 3400 → 2302 and 1598.

## 11. Service extensions

11.1. A `service.extended` event dated d moves the last day of service of one `ratable` invoice line, named by its `line_id`, to
`new_service_end`. It has no amount, is not a billing and does not cancel service. Other lines of the invoice keep their own
service end.

11.2. Let remaining be the line's cents scheduled after d, across all of its charges (after any credit note or cancellation
before it). Remove remaining from those days and spread it evenly over the days from the later of d + 1 and `service_start` to
`new_service_end`. As in rule 5.1, with n such days every day gets floor(remaining / n) cents and the first (remaining mod n)
days get one more cent. Cents scheduled on or before d do not move.

11.3. From d on, `new_service_end` is the line's service end in every rule that uses it, including a later extension.

Example: the line in 5.1 (10000 cents over 2026-10-17 to 2026-11-15) is extended on 2026-10-31 to 2026-12-14. Remaining 4995
cents move to Nov 1 to Dec 14 (44 days): Nov 1 to Nov 23 get 114 cents each and Nov 24 to Dec 14 get 113. October still
recognises 5005; November recognises 3413 and December 1582.

## 12. Charges during the service period

12.1. A later charge on an invoice (an installment) can be dated after its `service_start`. It is allocated under rule 4 on its
own date d and scheduled under rule 5 over each line's whole service period, from `service_start` to the line's service end in
force on d.

12.2. The cents of that schedule dated on or before d are recognised on d (a catch-up). The rest stay on their own days. For a
`point_in_time` line whose `service_start` is on or before d, the line's whole share is recognised on d.

Example: the line in 5.1 is paid in two charges of 5000 cents, dated 2026-10-16 and 2026-11-05. Each charge's schedule gives
167 cents to each day from Oct 17 to Nov 5 and 166 cents to each day from Nov 6 to Nov 15. October recognises 15 × 167 = 2505
cents (from the first charge only) and defers 2495. The second charge's 20 × 167 = 3340 cents dated on or before Nov 5 are
recognised on Nov 5, so November recognises 2495 + 3340 + 1660 = 7495 cents and its closing deferred balance is 0.
