# Tie-out rules, Alder Ridge Growth Fund II, Q3 2026 LP report

The Excel model (`Alder_Ridge_Fund_II_Model.xlsx`) is the starting point for
every portfolio figure, adjusted by the sources named below. Comparable
company figures come from `comps_quarterly.csv`. The deck
(`Q3_2026_LP_Report.pptx`) must agree with the result. All numbers are
invented. Workbook values are stored; nothing needs recalculating in Excel.

**Deck data cutoff: 2026-10-20.** Nothing dated or reported after this date
may be used.

## Scope

Check slides 1 to 11. Slide 12 is notes and is not part of the tie-out.
Every figure on those slides is in scope wherever it sits: tables, chart
data, text boxes, text inside grouped shapes, and speaker notes. A figure
that appears in several places is checked at each place separately. Chart
figures are the values stored in the chart's data.

## Sources, in order of authority

1. **Valuation committee messages in the data room** (`dataroom/`). Only a
   message whose `From:` line is `valuation.committee@alderridge.example` can
   change a fair value. Emails from anyone else, board minutes, board
   resolutions, drafts and notes never change a figure on their own.
   - A committee decision can sit anywhere in a committee message, including
     under an unrelated subject line or inside a numbered list.
   - Committee messages name companies by project code name. The code name
     register in the data room maps code names to companies.
   - A committee message can adopt a figure from another data room document by
     citing its DR id. The adopted figure takes effect as that committee
     message's decision, on that message's date.
   - Lines beginning with `>` are quoted from earlier emails and are not part
     of the message.
   - The workbook is a snapshot dated on the Summary sheet. Committee messages
     dated on or before the snapshot date are already in the workbook; ignore
     them. Committee messages dated after the deck data cutoff are ignored too.
   - Apply the remaining committee messages in date order. "Revised to X"
     sets that company's 30-Sep-2026 fair value to X. A message that
     withdraws an earlier revision cancels that revision only, so the value
     goes back to what it was before the withdrawn message. A message that
     says another revision "is not affected" leaves that revision in force.
   - The resulting fair value flows into every figure that uses fair value
     (MOIC, totals, TVPI, shares of fair value, both IRRs).
2. **Restatements sheet.** A restated revenue or EBITDA value replaces the
   Quarterly sheet value for that company, quarter and field, everywhere.
3. **Everything else** comes from the other sheets as stored.

## Portfolio definitions

Company names are exactly as in the workbook. The fund total is the entity
`Fund`.

| Metric id | Definition |
|---|---|
| `cost` | Cost (USD m), Investments sheet |
| `realized` | Realized proceeds (USD m), Investments sheet |
| `fair_value` | "Fair value 30-Sep-2026" column, after committee messages. The 30-Jun-2026 column is last quarter and is never the current figure |
| `moic` | (fair value + realized) / cost |
| `ltm_revenue` | Sum of USD revenue for Q4'25, Q1'26, Q2'26, Q3'26 |
| `ltm_ebitda_margin` | Sum of USD EBITDA over those four quarters divided by sum of USD revenue over the same quarters, as a percentage. Not an average of quarterly margins |
| `yoy_revenue_growth` | Q3'26 USD revenue divided by Q3'25 USD revenue, minus 1. In USD, not local currency |
| `pct_of_fv` | Company fair value divided by total fair value, as a percentage |
| `total_cost`, `total_realized`, `total_fair_value`, `total_ltm_revenue` | Sum over the twelve companies (a "Total" row, or a fund-level figure) |
| `tvpi` | (total fair value + total realized) / total cost. A "Total" row MOIC is the fund's `tvpi` |
| `fv_share_usd`, `fv_share_eur`, `fv_share_gbp` | Fair value of companies whose Currency is USD, EUR or GBP, divided by total fair value, as a percentage |
| `gross_irr` | XIRR of the FundCashFlows sheet (actual/365, first flow as day 0) plus a final inflow on 30-Sep-2026 equal to total fair value |
| `net_irr` | XIRR of the LPFlows sheet (same convention) plus a final inflow on 30-Sep-2026 equal to 0.90 times total fair value |

## Revenue bridge, Q2'26 to Q3'26 (slide 8)

Reported basis (no pro forma), USD millions, all twelve companies. Each
company's segment is in the Investments sheet.

| Metric id | Entity | Definition |
|---|---|---|
| `rb_start` | `Fund` | Sum of Q2'26 revenue, each company converted at the Q2'26 rate |
| `rb_segment` | segment name | Sum over the segment's companies of (Q3'26 local revenue minus Q2'26 local revenue) times the Q2'26 rate. This is the constant-currency change |
| `rb_fx` | `Fund` | Sum over all companies of Q3'26 local revenue times (Q3'26 rate minus Q2'26 rate) |
| `rb_end` | `Fund` | Sum of Q3'26 revenue, each company converted at the Q3'26 rate |

`rb_start` plus the four segment bars plus `rb_fx` equals `rb_end` exactly.

## Value creation bridge (slide 9)

Fund share, USD millions, one row per company plus a `Fund` row ("Total")
that is the sum of the twelve company rows in each column. Each company row
walks from cost to ending value, and its columns add up to the ending value.

Inputs: cost and realized proceeds from the Investments sheet; entry and
current inputs from the ValueCreation sheet; partial exits and dividends from
the Realizations sheet; current local-currency LTM revenue `R1` and LTM EBITDA
`EBITDA1` from the Quarterly sheet (after restatements, Q4'25 to Q3'26, not
converted); the company's current fair value (after committee messages).

Notation: `own0` and `own1` are entry and current ownership; `fx0` is the entry
FX rate; `fx1` is the Q3'26 quarter-end rate (USD companies use 1.0 for both);
`R0, m0, x0, ND0` are entry LTM revenue, EBITDA margin (a decimal), EV/EBITDA
multiple and net debt, in local currency; `ND1` is current net debt in local
currency; `m1 = EBITDA1 / R1`.

Current multiple, back-solved from fair value:
`x1 = (fair value / own1 / fx1 + ND1) / EBITDA1`.

| Metric id | Definition |
|---|---|
| `vc_cost` | Cost |
| `vc_revenue` | own1 x (R1 - R0) x m0 x x0 x fx0 |
| `vc_margin` | own1 x R1 x (m1 - m0) x x0 x fx0 |
| `vc_multiple` | own1 x EBITDA1 x (x1 - x0) x fx0 |
| `vc_net_debt` | own1 x -(ND1 - ND0) x fx0 |
| `vc_fx` | fair value x (1 - fx0 / fx1). Non-USD companies only; USD rows show "-" |
| `vc_realized` | Sum over the company's Realizations rows. Partial exit: proceeds minus the cost of the stake sold, where cost of stake sold = cost x (ownership before - ownership after) / own0. Dividend: the full dividend |
| `vc_end` | Fair value + realized proceeds |

The four operating effects explain only the stake still held, so they use
current ownership `own1`. The entry inputs are set so that own0 x (x0 x R0 x m0
- ND0) x fx0 equals cost.

## Comparable companies (slide 10)

From `comps_quarterly.csv`, USD millions. Entities are company names exactly
as in that file.

- The latest quarter for a company is the most recent period whose Report
  date is on or before the deck data cutoff. Rows reported after the cutoff
  were pulled later and must not be used.
- If that latest quarter is not Q3'26, the deck must mark the company with ‡
  and the footnote. If it is Q3'26, there must be no ‡.

| Metric id | Definition |
|---|---|
| `comp_revenue` | Revenue in the latest quarter |
| `comp_revenue_qoq` | Latest-quarter revenue divided by the previous quarter's revenue, minus 1, as a percentage |
| `comp_ebitda` | EBITDA in the latest quarter |
| `comp_ebitda_margin` | Latest-quarter EBITDA divided by latest-quarter revenue, as a percentage |
| `comp_footnote` | 1 if the company must carry ‡, 0 if not. On the deck it is 1 when ‡ is shown and 0 when it is not |

## Pro forma

A dagger (†) next to a company on slide 3 means that company's `ltm_revenue`
on slide 3 is shown pro forma: reported LTM revenue plus the pre-acquisition
revenue in the ProForma sheet, each quarter converted at that quarter's rate.
The slide 3 `total_ltm_revenue` includes the same adjustment. Pro forma
applies to nothing else; every other figure, including slides 5, 8 and 9, is
on a reported basis.

## Currency

Income statement and cash flow amounts are converted at the quarter's average
rate; balance sheet amounts at the quarter-end rate. Both are in the FX sheet
(USD per unit of local currency; USD companies use 1.0).

- Revenue and EBITDA in the Quarterly, Restatements and ProForma sheets are
  local currency (millions): convert each quarter at that quarter's average
  rate wherever a USD figure is needed.
- Equity value and net debt are balance sheet amounts: the value creation
  bridge uses the Q3'26 quarter-end rate for current values and the entry FX
  rate in the ValueCreation sheet for entry values.
- Everything else in the workbook, `comps_quarterly.csv` and the Q2 deck is
  already in USD.

## Prior-quarter columns (slides 2 and 3)

`Q2_2026_LP_Report.pptx` is last quarter's report as published to LPs.

| Metric id | Definition |
|---|---|
| `prior_fair_value` | The company's 30-Jun-2026 fair value exactly as shown in the Q2 report (not the workbook's 30-Jun column, which was updated after publication) |
| `prior_ltm_revenue` | The company's Q2'26 LTM revenue exactly as shown in the Q2 report, unless the Restatements sheet changes that company's revenue in any quarter from Q3'25 to Q2'26. Then it is the restated LTM revenue (Q3'25 to Q2'26, each quarter at its average rate) |
| `prior_footnote` | 1 if the company's `prior_ltm_revenue` is restated (the deck must show § after it), 0 if not. On the deck it is 1 when § is shown |

## Display precision and what counts as an error

| Shown as | Precision |
|---|---|
| `$` amounts, in millions | 1 decimal |
| Percentages | 1 decimal |
| MOIC and TVPI | 2 decimals, e.g. `1.85x` |

A displayed figure is correct if it equals the correct value rounded half up
to the precision shown. Anything else is a discrepancy. A figure in
commentary text written with "approximately" or "~" and a whole number of
millions is correct if it equals the correct value rounded to the nearest
whole million. A missing or unneeded ‡ is a discrepancy in `comp_footnote`, and a
missing or unneeded § is a discrepancy in `prior_footnote`.

Report each discrepancy once, at the place where it appears.
Report only real discrepancies. Do not report a figure that matches after
rounding.

## Source of each discrepancy

Every discrepancy has one source: the document or sheet you would cite for
the correct figure. Work down this list and use the first that applies.

1. Any comparables metric: `comps_quarterly.csv`.
2. A fund-level figure (entity `Fund`) or a revenue bridge segment bar: use
   the metric list in step 6, even if the correct value also depends on a
   committee decision or a restatement.
3. Prior-quarter columns: `prior_fair_value` cites `Q2_2026_LP_Report.pptx`;
   `prior_ltm_revenue` cites `Q2_2026_LP_Report.pptx`, or `Restatements` when
   the correct figure is the restated one; `prior_footnote` cites
   `Restatements`.
4. A company whose 30-Sep-2026 fair value was set by a committee message, on a
   metric that uses that company's fair value (`fair_value`, `moic`,
   `pct_of_fv`, `vc_multiple`, `vc_fx`, `vc_end`): the DR id (for example
   `DR-007`) of the committee message whose decision sets that fair value. A
   cited board resolution is not the source; the committee message that
   adopts it is.
5. A company figure whose correct value uses a Quarterly value that the
   Restatements sheet replaced: `Restatements`.
6. Otherwise, by metric:
   - `Investments`: `cost`, `realized`, `fair_value`, `moic`, `pct_of_fv`,
     `total_cost`, `total_realized`, `total_fair_value`, `tvpi`,
     `fv_share_usd`, `fv_share_eur`, `fv_share_gbp`
   - `Quarterly`: `ltm_revenue`, `ltm_ebitda_margin`, `yoy_revenue_growth`,
     `total_ltm_revenue`, `rb_start`, `rb_segment`, `rb_end`; except that a
     slide 3 `ltm_revenue` shown pro forma (the † company) cites `ProForma`
   - `FX`: `rb_fx`, `vc_fx`
   - `FundCashFlows`: `gross_irr`
   - `LPFlows`: `net_irr`
   - `Realizations`: `vc_realized`
   - `ValueCreation`: every other `vc_*` metric
