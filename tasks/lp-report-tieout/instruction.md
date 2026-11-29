# Tie out a quarterly LP report

You are an analyst at a growth equity fund. The Q3 2026 LP report is about to
go out. Before it does, check that every number in the deck agrees with the
model, the data room and the comparables data behind it.

Files are in `/app/lp_pack/`:

- `Alder_Ridge_Fund_II_Model.xlsx`: the fund model
- `dataroom/`: about 40 documents (emails, minutes, resolutions, notices,
  drafts) with an `index.md`. A few of them change figures; most do not.
- `comps_quarterly.csv`: quarterly data for public comparable companies
- `Q2_2026_LP_Report.pptx`: last quarter's report, as published to LPs
- `Q3_2026_LP_Report.pptx`: the deck to check
- `tie-out-rules.md`: which source wins, every metric definition, currency
  rules, display precision and what counts as an error. Read it first; it
  decides every judgement call.

`python3` with `openpyxl` and `python-pptx` is installed.

## Task

Find every number on slides 1 to 11 that does not match what the rules give.
Everything on those slides is in scope: tables, chart data, text boxes, text
inside grouped shapes, speaker notes, and the ‡ and § markers. Do not edit the input files.

Write `/app/output/discrepancies.json`:

```json
{
  "discrepancies": [
    {
      "slide": 2,
      "entity": "Example Company",
      "metric": "fair_value",
      "reported_value": 10.5,
      "correct_value": 12.0,
      "source": "Investments"
    }
  ]
}
```

- `slide`: slide number, starting at 1.
- `entity`: one of
  - a portfolio company name exactly as in the workbook,
  - `Fund` for fund totals (including every "Total" row and the start, FX and
    end bars of the revenue bridge),
  - a segment name exactly as in the workbook, for revenue bridge segment bars,
  - a comparable company name exactly as in `comps_quarterly.csv`.
- `metric`: one of the metric ids defined in `tie-out-rules.md`:
  `cost`, `realized`, `fair_value`, `moic`, `ltm_revenue`, `ltm_ebitda_margin`,
  `yoy_revenue_growth`, `pct_of_fv`, `total_cost`, `total_realized`,
  `total_fair_value`, `total_ltm_revenue`, `tvpi`, `gross_irr`, `net_irr`,
  `fv_share_usd`, `fv_share_eur`, `fv_share_gbp`, `rb_start`, `rb_segment`,
  `rb_fx`, `rb_end`, `vc_cost`, `vc_revenue`, `vc_margin`, `vc_multiple`,
  `vc_net_debt`, `vc_fx`, `vc_realized`, `vc_end`, `prior_fair_value`,
  `prior_ltm_revenue`, `prior_footnote`, `comp_revenue`, `comp_revenue_qoq`,
  `comp_ebitda`, `comp_ebitda_margin`, `comp_footnote`.
- `reported_value`: the number as shown in the deck, as a plain number in the
  unit displayed (`$m`, `%` or `x`; write `21.0` for `21.0%`, `1.85` for
  `1.85x`). For `comp_footnote` and `prior_footnote`, 1 if the marker (‡ or §)
  is shown and 0 if not.
- `correct_value`: the number the rules give, in the same unit, rounded to the
  precision the deck displays. For the two marker metrics, 1 or 0.
- `source`: where the correct figure comes from, written exactly as the rules
  file's "Source of each discrepancy" section says: a data room id such as
  `DR-007`, `comps_quarterly.csv`, `Q2_2026_LP_Report.pptx`, or a workbook
  sheet name (`Investments`, `Quarterly`, `Restatements`, `ProForma`, `FX`,
  `FundCashFlows`, `LPFlows`, `ValueCreation`, `Realizations`).

One entry per erroneous figure. A figure counts as found only when `slide`,
`entity` and `metric` match, both values are within one unit of the last
displayed digit of the truth (0.1 for `$m` and `%`, 0.01 for `x`; exact for
the marker metrics), and `source` is right. A right figure with the wrong
source counts as not found. Entries for figures that are not discrepancies count
against you. Missed discrepancies also count against you.

## Grading

Reward is the F1 score of your list: precision is the share of your entries
that are found (as defined above), recall is the share of real discrepancies
you found. An empty or missing file scores 0.
