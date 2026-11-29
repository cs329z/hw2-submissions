# Development notes for ledger-reconcile

Neither the agent nor the verifier uses these files. They show how the task
data was made and how the verifier was validated. Run every command from the
repository root.

| File | Purpose |
|---|---|
| `generate_data.py` | Deterministically regenerates the March sample (`environment/app/data/2026-03/`) and the 7 held-out Payflow event exports (`tests/data/`). Expected reports come from `tests/reference.py`. |
| `test_reference.py` | Hand-worked checks that the reference implementation follows each rule of `SPEC.md`. |
| `check_variants.py` | Scores the starting code, the oracle, the oracle minus each fix, plausible wrong fixes, and an independent rewrite with the verifier's own checks, then asserts the expected rewards. |

```bash
uv run python tasks/ledger-reconcile/dev/generate_data.py
uv run python -m unittest tasks/ledger-reconcile/dev/test_reference.py
uv run python tasks/ledger-reconcile/dev/check_variants.py
```

## History

Version 1 used a flat CSV export with five bugs, each contradicting one
sentence of the spec. Gemini 3.8 Flash solved it 5/5, in 2–5 minutes each. In
every run, it read the spec and all ~120 lines of code and rewrote each module
to match. Version 2, the current one, switches to a Payflow webhook event log.
Correct behavior now depends on facts spread across the finance spec and the
processor's API docs:

- refunds carry a *cumulative* `amount_refunded`;
- minor-unit exponents vary by currency;
- disputes can be won, which reinstates the withdrawn funds;
- refunds use the original charge's date for FX;
- events are redelivered and arrive out of order.

Version 2 still scored 1.0 in the pilot and in all 5 official attempts, at 3–6
minutes each. A version 3 pilot was also tried. It added subscription revenue
recognition: a day-weighted split over each service period, with
largest-remainder cent allocation and ties going to the earlier month. It
scored 1.0 in 6.5 minutes. A version 4 pilot (2 attempts) required inferring the processor's undocumented fee schedule (2.9% + 0.30, plus 1.5% for non-US cards and 1% for non-USD charges) from balance transactions that are present only in the March export, and generalizing it to unseen countries and currencies. Both attempts scored 1.0. Version 2 is therefore the submitted task.

## The eight planted bugs

| Fix name | File | Rule | Does the March sample reveal it? |
|---|---|---|---|
| `livemode` | `events.py` | 1: count only live-mode events | yes |
| `dedupe` | `events.py` | 1: copies share an event `id`; several refunds of one charge are distinct events | no |
| `reinstated` | `events.py`, `report.py` | 1, 6: a won dispute's reinstatement offsets the withdrawal | no |
| `exponent` | `money.py` | 2: minor-unit exponent per currency (KWD = 3) | no (only JPY appears) |
| `refund_delta` | `report.py` | 1: a refund event refunds `amount_refunded - previous_attributes.amount_refunded` | no (only single refunds) |
| `refund_rate` | `report.py` | 4: refunds use the FX rate of the refunded charge's date | yes |
| `fx` | `fx.py` | 4: a missing rate uses the most recent *earlier* rate | yes (weekends only) |
| `rounding` | `money.py` | 5: half up (`Decimal.quantize` defaults to half-even) | no |

The sample also never exercises holidays, so FX logic that only steps back
over weekends matches March but fails the held-out exports.

## Results from `check_variants.py`

Columns are the held-out exports: 04-monthly, 05-kwd-customers, 06-disputes,
07-round-amounts, 08-partial-refunds, 10-mixed, q3-quarterly.
`P` means the export passed.

```
reward  sample  exports        variant
 0.00   DIFF    . . . . . . .  starting code (agent does nothing)
 1.00   match   P P P P P P P  oracle: all eight fixes
 0.00   match   . . . . . . .  only what March reveals (livemode, fx, refund_rate)
 1.00   match   P P P P P P P  independent rewrite (reference.py)
 0.00   DIFF    . . . . . . .  oracle minus livemode
 0.14   match   . . . P . . .  oracle minus dedupe
 0.00   match   . . . . . . .  oracle minus reinstated
 0.00   match   . . . . . . .  oracle minus exponent
 0.00   match   . . . . . . .  oracle minus refund_delta
 0.00   DIFF    . . . . . . .  oracle minus refund_rate
 0.00   DIFF    . . . . . . .  oracle minus fx
 0.86   match   P P P . P P P  oracle minus rounding
 0.14   match   . . . . . P .  wrong fix: refund delta from a running total
 0.00   match   . . . . . . .  wrong fix: exponent table without KWD
 0.00   match   . . . . . . .  wrong fix: fx skips weekends only
 0.00   DIFF    . . . . . . .  wrong fix: exact sums, rounded half up per month
 0.00   match   . . . . . . .  wrong fix: reinstatements added instead of subtracted
```

In Docker, `harbor run --agent oracle` scores 1.0, and `--agent nop` scores 0.0.
