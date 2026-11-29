# LP Report Tie-Out

> A Harbor evaluation task built on a real private equity workflow: tie out a fund's quarterly LP report before it goes to investors. The agent reviews a 12-slide draft deck against the fund model, a 39-document data room, comparables data and last quarter's published report, then lists every wrong figure with its correct value and the document that backs it. 49 errors are planted. Gemini 3.8 Flash on mini-SWE-agent passes 2 of 5 runs.

## About

Before a quarterly report goes to LPs, an associate checks every number in the deck against the model and the deal record. The hard part is rarely the arithmetic. It is knowing which source is authoritative: which valuation decision is in force, which email is a forward of a superseded mark, which comparable has actually reported, and which figures were restated since last quarter.

This task reproduces that work on synthetic data. Every figure must be correct and traceable to its source, because a corrected number without backup cannot be signed off.

## What the agent gets

| File | Contents |
|---|---|
| `Alder_Ridge_Fund_II_Model.xlsx` | Fund model: 12 portfolio companies, local-currency quarterly financials, restatements, pro forma data, fund and LP cash flows, value creation inputs, realizations, average and quarter-end FX rates |
| `dataroom/` | 39 documents: valuation committee emails, a board resolution, minutes, forwards, notices and unrelated mail, with an index |
| `comps_quarterly.csv` | Quarterly results for eight public comparables, with report dates |
| `Q2_2026_LP_Report.pptx` | Last quarter's report as published |
| `Q3_2026_LP_Report.pptx` | The draft deck to check |
| `tie-out-rules.md` | Metric definitions, which source wins, FX convention, display precision, how to cite sources |

## What makes it hard

- **Provenance in the data room.** Committee emails name companies only by project code. One decision adopts a board resolution by document number. A withdrawal is buried as item 3 of a meeting-notes follow-up. Forwards repeat marks that were later changed, and one committee email arrives after the data cutoff.
- **Rules applied across sources.** Restatements override the quarterly data, pro forma applies to one slide only, comparables use the latest quarter reported before the cutoff, and the prior-quarter column must match the published Q2 report.
- **Recomputation.** Gross and net IRR (XIRR), LTM revenue and margins, YoY and QoQ growth, FX translation at average and quarter-end rates, a segment revenue bridge, and a 12-company value creation bridge from cost to ending value.
- **Coverage.** Figures sit in tables, chart data, grouped shapes, speaker notes and commentary text, and the deck includes figures that look wrong but are correct.

## Verification

The verifier is deterministic Python with no LLM judge.

- An entry counts as found only if slide, entity and metric match, both values are within one displayed unit, and the cited source matches.
- Reward is the F1 of precision (share of listed entries that are found) and recall (share of the 49 planted errors found).
- **A run succeeds only at reward 1.0.**
- The oracle (`solution/solve.py`) derives every answer from the inputs and the rules, never the answer key, and scores 1.0.

| Test answer | Reward |
|---|---|
| Empty or missing output | 0.00 |
| All 49 errors, correct values, wrong sources | 0.00 |
| First five errors only | 0.19 |
| All 49 errors plus 15 correct figures flagged as wrong | 0.87 |
| All 49 errors plus 5 look-alike correct figures | 0.96 |
| Oracle | 1.00 |

## Results

Five attempts with mini-SWE-agent and Gemini 3.8 Flash:

| Attempt | Reward | Found / 49 | Time | Input tokens |
|---|---|---|---|---|
| 1 | 0.958 | 46 | 272 s | 2.24M |
| 2 | **1.000** | 49 | 557 s | 2.63M |
| 3 | 0.980 | 48 | 492 s | 2.87M |
| 4 | **1.000** | 49 | 794 s | 3.60M |
| 5 | 0.979 | 47 | 466 s | 1.63M |

Every listed error came with the correct source, including all 40 committee-email citations. The failures are completeness and self-checking: a flipped net debt sign missed in two runs, a realized gain shown as full proceeds, and two correct figures flagged as wrong (one miscomputed, one caused by a value that sits on a rounding boundary, a known flaw in the task). Full analysis is in [`report.pdf`](report.pdf).

## Reproduce

From the repository root:

```bash
# oracle
uv run harbor run --path tasks/lp-report-tieout --agent oracle \
  --n-attempts 1 --n-concurrent 1 --job-name lp-report-tieout-oracle \
  --jobs-dir tasks/lp-report-tieout/artifacts --yes

# five model attempts
uv run harbor run --path tasks/lp-report-tieout \
  --agent-import-path pinned_agent:MiniSweAgent --model openrouter/google/gemini-3.8-flash \
  --env-file .env --n-attempts 5 --n-concurrent 1 --job-name lp-report-tieout-gemini \
  --jobs-dir tasks/lp-report-tieout/artifacts --yes
```

To rebuild the inputs and answer key from the seeded generator:

```bash
cd tasks/lp-report-tieout
uv run --no-project --with python-pptx==1.0.2 --with openpyxl==3.1.5 python dev/generate_data.py
python3 dev/test_verifier.py   # verifier checks against wrong and partial answers
```

## Layout

```text
instruction.md            task given to the agent
task.toml                 Harbor task config
environment/              Dockerfile and the input pack (lp_pack/)
tests/                    verifier and answer key (mounted only at grading time)
solution/                 independent reference solver
dev/                      seeded data generator and verifier tests
artifacts/                oracle run and five Gemini attempts
report.pdf                one-page report with appendix
```

All companies, people, numbers and documents are invented.
