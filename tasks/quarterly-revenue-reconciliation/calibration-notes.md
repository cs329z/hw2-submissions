# Difficulty calibration notes

Record of how this task's difficulty was calibrated. Kept outside `artifacts/`
so that the submitted `-gemini` job holds exactly the five attempts against the
finalised task, per Section 4.3's instruction to run the five attempts once the
task is final.

Agent throughout: `mini-SWE-agent` with `openrouter/google/gemini-3.8-flash`,
the scaffold and model Section 4.3 pins. The handout awards the first 5 of the
20 Difficulty points only if the agent succeeds in **at most two of five
attempts**.

The artifacts for rounds 1 and 2 were deleted when the task was rewritten, so
those rounds survive only as the summaries below. Round 3's artifacts were kept
as a snapshot outside the repository.

---

## Round 1 — six rules as a numbered list

Four planted defects: superseded order rows, quarter-boundary orders in the
UTC/Pacific gap, cross-quarter refunds, per-date FX. Deliverable: four figures
in `answer.json`.

| attempt | reward | steps | tokens in | tokens out |
|---|---|---|---|---|
| 5o54oqc | 1.00 | 17 | 82,196 | 5,375 |
| 9FZLFhH | 1.00 | 20 | 136,198 | 6,194 |
| JnnobuE | 1.00 | 33 | 306,928 | 9,089 |
| KVs8BR4 | 1.00 | 32 | 494,584 | 15,747 |
| tmkstFQ | 1.00 | 23 | 222,996 | 10,480 |

**5/5 solved.** Job runtime 13m50s.

Every trajectory had the same shape: probe each numbered rule with a short
`python3 -c` one-liner, then write one script implementing the rules in the
order they were listed. The timezone rule, expected to be the hardest, cost
nothing — `pandas` does `tz_convert('America/Los_Angeles')` in one call. The
shortest attempt reached the answer in 17 steps with no wrong turns.

Diagnosis: the task was rule-to-idiom translation, which this agent is strong
at. No step required it to question the data.

## Round 2 — prose policy, ten rules

Changes: the instruction became a controller's memo in prose instead of a
numbered list; FX moved to business-day publication with a stated fallback to
the most recent earlier rate; refund rows gained supersession by `refund_id`;
orders refunded in full left the order count while still reducing revenue,
which decoupled the count from the money.

| attempt | reward | steps |
|---|---|---|
| AbuhrZE | 1.00 | 34 |
| Bnbr5EJ | 1.00 | 22 |
| CsHtEdF | 1.00 | 32 |
| QuiT7HJ | 1.00 | 35 |
| TeKPPr5 | 1.00 | 33 |

**5/5 solved**, all four keys exact in every attempt.

The new defects did bite: the trajectories discuss weekends and holidays, use
`merge_asof` and `ffill` for the as-of rate join, and three of the five hit a
`Traceback` and recovered from it. Step counts rose from 17–33 to 22–35. It
simply handled all of them.

Diagnosis: more stated rules of the same kind do not reduce the success rate.
The agent probes, fails, adjusts and converges, because every rule is
verifiable by inspecting the data in front of it.

## Round 3 — reusable program, graded on five unseen exports

Change of axis rather than degree, modelled on the anti-reward-hacking
escalation in the Terminal-Bench task from Section 3.3, where the graded network
is swapped before verification. Here the deliverable became an executable
`/app/reconcile.py` taking `--data`, `--quarter` and `--out`, and the verifier
runs it on five exports: the one the agent developed against, a second export
for the same quarter, 2025 Q4 (spans the end of DST), a quarter with a nine-day
gap in the published rates, and 2026 Q1 (spans the start of DST). Tuning figures
until they look right stops working, because the visible export gives no
feedback about the other four.

| attempt | reward | steps | A | B | C | D | E |
|---|---|---|---|---|---|---|---|
| DRBFgF4 | 1.00 | 38 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| EjfJwhd | 1.00 | 33 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| QgzfK2W | 1.00 | 34 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| f24yASS | 1.00 | 40 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| yWMfBiz | 1.00 | 39 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

**5/5 solved**, all 25 instance scores at 1.00.

Verifier probes confirmed the escalation was real, not cosmetic: a program that
hard-codes the visible instance's figures scores 0.20, one that ignores
`--quarter` 0.40, a fixed −7h Pacific offset 0.65, an FX fallback capped at
three days 0.40. The agent avoided all of these on every attempt. In the
shortest attempt (EjfJwhd, 33 steps) it rewrote `reconcile.py` five times before
submitting, so it was genuinely iterating rather than getting it right first try.

Diagnosis: generalisation to unseen exports and quarters is also within reach.
Across rounds 1–3 the task only ever asked the agent to *implement* a stated
procedure, which is what it is good at.

## Round 4 — one inference step

Change of kind rather than degree. Every round so far had only asked the agent
to *implement* a stated procedure, so round 4 added the task's one genuine
inference step: the export replays a sale under two different `order_id`s, and
the memo states only the principle — one sale counts once — without saying what
identifies a replay. The `order_id` supersession rule cannot see it, because the
two records carry different ids. 45 replayed sales were planted per instance,
with the generator asserting that no two genuinely distinct sales collide on the
signature, so that any reasonable choice of signature yields the same answer.

| attempt | reward | steps | A | B | C | D | E |
|---|---|---|---|---|---|---|---|
| 42KUCFQ | 1.00 | 69 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| wwKuHgP | 1.00 | 48 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| t2H8X9S | 1.00 | 68 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| MDGvHGH | 1.00 | 67 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| qmN9Bri | 1.00 | 62 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

**5/5 solved**, all 25 instance scores at 1.00.

Verifier probes for the new rule: a program that does not collapse replays
scores 0.25 on every instance, losing three of four keys. Three different
signatures all score 1.00 — customer with instant, amount and currency; the same
without the customer; and customer with instant alone — so the rule does not
require guessing the oracle's exact choice.

The inference turned out to be shallow. In the shortest attempt (wwKuHgP, 48
steps) the agent checked `order_id` duplicates at step 6, `refund_id` duplicates
at step 7, and at step 8 tested
`['customer_id', 'created_at', 'currency', 'amount']` as its first guess, which
is exactly right. The correct signature is the natural first hypothesis, so
stating the principle without the method cost the agent almost nothing.

What the round did change is the cost: step counts rose to 48–69, against 33–40
in round 3 and 17–33 in round 1. Making the signature counter-intuitive instead
would have bought difficulty at the price of an unstated assumption, which
Section 4.1 rules out and the Fidelity criterion penalises, so this was the end
of the line for escalation along this axis.

---

## What the three (now four) rounds establish

The agent is close to saturation on carefully-specified reconciliation work.
Ten interacting rules did not reduce its success rate, nor did presenting them
as prose, nor did requiring the result to generalise to exports and quarters it
had never seen. Its one failure in this assignment, on the Terminal-Bench
model-extraction task in Section 3.3, came from a different shape of problem:
there it had to invent a numerical method and choose thresholds with no way to
check them, and it fitted them to the only network it could observe. The
distinction that matters for this agent is not how many rules a task has, nor
whether it must generalise, but whether the task contains a judgement it cannot
verify from its environment.

---

## Appendix: the program the agent submitted in round 3, attempt EjfJwhd

```bash
cat << 'EOF' > /app/reconcile.py
#!/usr/bin/env python3
import argparse
import json
import os
import sys
import pandas as pd


def parse_args():
    parser = argparse.ArgumentParser(description="Quarterly revenue close reconciliation tool.")
    parser.add_argument("--data", required=True, help="Path to data directory containing orders.csv, refunds.csv, fx_rates.csv")
    parser.add_argument("--quarter", required=True, help="Quarter in YYYYQn format, e.g. 2025Q3")
    parser.add_argument("--out", required=True, help="Path to output JSON file")
    return parser.parse_args()


def main():
    args = parse_args()

    orders_path = os.path.join(args.data, "orders.csv")
    refunds_path = os.path.join(args.data, "refunds.csv")
    fx_path = os.path.join(args.data, "fx_rates.csv")

    orders = pd.read_csv(orders_path)
    refunds = pd.read_csv(refunds_path)
    fx = pd.read_csv(fx_path)

    # Empty result template
    def write_empty_result():
        result = {
            "net_revenue_usd": 0.0,
            "gross_revenue_usd": 0.0,
            "refunds_usd": 0.0,
            "orders_counted": 0
        }
        out_dir = os.path.dirname(args.out)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        sys.exit(0)

    if orders.empty:
        write_empty_result()

    # 1. Authoritative rows:
    # "Both the orders and the refunds export come out of the operational system append-only...
    # In each case the row with the most recent updated_at is the one that reflects reality,
    # and the earlier rows are superseded in full — their amounts and their statuses both."
    orders["updated_at_dt"] = pd.to_datetime(orders["updated_at"], utc=True)
    orders = orders.sort_values("updated_at_dt").groupby("order_id", as_index=False).last()

    if not refunds.empty:
        refunds["updated_at_dt"] = pd.to_datetime(refunds["updated_at"], utc=True)
        refunds = refunds.sort_values("updated_at_dt").groupby("refund_id", as_index=False).last()

    # 2. Quarter and Pacific calendar date for orders:
    # "We report on the Pacific calendar, so a quarter opens and closes at midnight America/Los_Angeles.
    # Both exports timestamp everything in UTC... An order's quarter is fixed by when the customer placed it."
    orders["created_at_dt"] = pd.to_datetime(orders["created_at"], utc=True)
    orders["created_at_la"] = orders["created_at_dt"].dt.tz_convert("America/Los_Angeles")
    orders["quarter"] = orders["created_at_la"].apply(lambda dt: f"{dt.year}Q{(dt.month - 1) // 3 + 1}")
    orders["date_la"] = orders["created_at_la"].dt.strftime("%Y-%m-%d")

    # 3. Revenue recognition filtering:
    # "We recognise revenue only on orders that reached completed. Orders sitting in cancelled or pending
    # contribute nothing, and what matters is the status on the authoritative row."
    target_quarter = args.quarter.strip()
    rec_orders = orders[(orders["quarter"] == target_quarter) & (orders["status"] == "completed")].copy()

    if rec_orders.empty:
        write_empty_result()

    # Ensure amount is float
    rec_orders["amount"] = rec_orders["amount"].astype(float)

    # 4. FX rate matching:
    # "Use the rate that applied on the Pacific calendar date the order was placed — not a quarter average,
    # and not the latest rate in the file... Where an order falls on a date with no published rate, use the
    # most recent published rate before it, however far back that turns out to be. Our base currency is listed
    # at a rate of exactly 1.0, so it needs no special handling."
    if not fx.empty:
        fx["date_dt"] = pd.to_datetime(fx["date"])
        fx["usd_per_unit"] = fx["usd_per_unit"].astype(float)
        fx_sorted = fx.sort_values("date_dt")

        rec_orders["date_dt"] = pd.to_datetime(rec_orders["date_la"])
        rec_orders = rec_orders.sort_values("date_dt")

        rec_orders = pd.merge_asof(
            rec_orders,
            fx_sorted,
            by="currency",
            on="date_dt",
            direction="backward"
        )
    else:
        rec_orders["usd_per_unit"] = float("nan")

    # Ensure USD currency always has rate 1.0 even if not listed in fx_rates
    rec_orders.loc[rec_orders["currency"] == "USD", "usd_per_unit"] = 1.0

    # 5. Refunds attribution:
    # "Refunds belong to the quarter of the order they reverse, never to the quarter in which we happened
    # to issue them. A refund against an order from the quarter we are closing still reduces that quarter's
    # revenue even if we paid it out months later... Convert a refund at the same rate you used for the order
    # it reverses. Refunds against orders we are not recognising for the quarter are simply out of scope."
    if not refunds.empty:
        refunds["amount"] = refunds["amount"].astype(float)
        refunds_agg = refunds.groupby("order_id", as_index=False)["amount"].sum()
        refunds_agg.rename(columns={"amount": "refund_amount"}, inplace=True)
        rec_orders = rec_orders.merge(refunds_agg, on="order_id", how="left")
        rec_orders["refund_amount"] = rec_orders["refund_amount"].fillna(0.0)
    else:
        rec_orders["refund_amount"] = 0.0

    # Calculate USD amounts
    rec_orders["amount_usd"] = rec_orders["amount"] * rec_orders["usd_per_unit"]
    rec_orders["refund_usd"] = rec_orders["refund_amount"] * rec_orders["usd_per_unit"]

    gross_revenue_usd = float(rec_orders["amount_usd"].sum())
    refunds_usd = float(rec_orders["refund_usd"].sum())
    net_revenue_usd = gross_revenue_usd - refunds_usd

    # 6. Order count:
    # "An order whose refunds add up to the full order amount or more — compared in the order's own currency,
    # against the authoritative figures — was not a sale we kept, so it must not appear in that count."
    kept_orders = rec_orders["refund_amount"] < (rec_orders["amount"] - 1e-6)
    orders_counted = int(kept_orders.sum())

    result = {
        "net_revenue_usd": round(net_revenue_usd, 2),
        "gross_revenue_usd": round(gross_revenue_usd, 2),
        "refunds_usd": round(refunds_usd, 2),
        "orders_counted": orders_counted
    }

    out_dir = os.path.dirname(args.out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)


if __name__ == "__main__":
    main()
EOF
chmod +x /app/reconcile.py```
