# Extract headline figures from 10-Q filings

Our team pulls ten headline numbers out of every company's quarterly report (Form 10-Q) filed with
the SEC. We want a parser that does this from the raw filing HTML, with no XBRL tags and no AI model.

Write `/app/extract.py`. We will run it like this:

```
python3 /app/extract.py /path/to/filing.htm
```

It must print one JSON object to stdout (compact or pretty-printed, with nothing else on stdout) with exactly these ten keys:

| Key | What it is |
|---|---|
| `period_end` | Last day of the quarter the report covers (the cover page's "for the quarterly period ended" date), as `YYYY-MM-DD`. |
| `revenue` | Total revenue for the **three months** ending on `period_end`: the top-line "Total revenues", "Net sales", "Revenues" (or similar) line of the income statement. |
| `operating_income` | Operating income (loss) for the same three months, such as "Operating income" or "Loss from operations". |
| `net_income` | Net income (loss) for the same three months **attributable to the company**: after any non-controlling interests, before preferred dividends or accretion. If the company has no non-controlling interests, this is the "Net income (loss)" line. |
| `eps_diluted` | Diluted earnings (loss) per share for the same three months, in dollars per share. |
| `diluted_shares` | Weighted-average diluted shares for the same three months, as a number of shares. It is on the income statement or in the earnings-per-share note. |
| `total_assets` | Total assets at `period_end` (balance sheet). |
| `cash_and_equivalents` | The "Cash and cash equivalents" line of the balance sheet at `period_end` (not restricted cash). |
| `stockholders_equity` | Total stockholders' (shareholders') equity attributable to the company at `period_end`, **excluding** non-controlling interests. A deficit is negative. |
| `operating_cash_flow_ytd` | Net cash provided by (used in) operating activities for the fiscal **year-to-date** period ending on `period_end` (the current column of the cash flow statement). |

Units:
- Report amounts in plain dollars and shares, not in the "in thousands" or "in millions" units the tables use. `$1,234` in a table marked "in thousands" is `1234000`.
- Losses and cash outflows are negative.
- Use `null` for a value you cannot find.

## What you have

- `/app/filings/filing_01.htm` … `filing_12.htm`: real 10-Q filings from 12 companies for quarters ending July–September 2026, as filed on SEC EDGAR, with the inline XBRL markup removed.
- `/app/answers.json`: the correct values for those 12 filings, in the output format above. They come from each company's own XBRL tags.
- Python 3.12 with `beautifulsoup4`, `lxml`, `html5lib` and `pandas` installed.

## How you are graded

- We run your script on **24 hidden 10-Q filings from other companies**: same kind of document, same period, also with XBRL removed. The training filings are not in the hidden set.
- Each filing gets at most 60 seconds.
- The script runs as an unprivileged user with **no network access**. It must work from the HTML alone, so don't call EDGAR, other web services or AI models.
- Some hidden filings may differ from the versions on EDGAR, so read every value from the file you are given.
- Everything under `/app` except `filings/` and `answers.json` must total less than 1 MB, or the score is 0.

A filing counts as correct only if **all ten** of its values are correct, because a row of figures with one wrong number can't be used. Reward is the fraction of the 24 hidden filings that are correct.
- `period_end` must match exactly.
- A number is correct if it is within 0.01% of the true value, or within half of the last digit printed in the filing. For example, ±$500 for an amount printed in thousands, or ±0.005 for EPS.

The training filings show the variety you should expect, but the hidden companies will lay out their statements differently. Write a parser that generalizes; don't special-case the 12 files.
