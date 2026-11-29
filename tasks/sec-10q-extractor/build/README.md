# How the task data was built

These scripts rebuild `environment/filings/`, `environment/answers.json`, `tests/hidden/` and `tests/answers.json` from SEC EDGAR. They are kept for reproducibility and review. Harbor doesn't use them, and the agent never sees them.

1. `frames.py`: uses the XBRL frames API to find companies whose calendar-Q3-2026 10-Q reports every field.
2. `pick.py`: keeps a random sample of recent (filed from 2026-10-15) inline-XBRL 10-Qs from non-financial companies (SIC not 6xxx).
3. `download.py`: downloads each filing's primary HTML document. Companies with assets under $50M are skipped.
4. `build_truth.py`: builds the answer key from each filing's own inline XBRL tags. It uses non-dimensional facts only, for the three-month period, the period-end instant, or the longest year-to-date period. Among duplicate facts it takes the most precise one. A filing is rejected if a field is missing, appears only in hidden facts, or has conflicting values.
5. `strip_ix.py`: removes all inline-XBRL markup, hidden facts and comments. The output is ASCII with HTML entities.
6. `build_task.py`: splits the filings into 12 training and 24 hidden. It also makes two canary hidden filings by editing quarterly revenue everywhere it is printed and updating the key.

Two sampled hidden filings were swapped out as ambiguous: Edison International (a combined two-registrant 10-Q) and Harte Hanks (its balance-sheet cash line includes restricted cash). NVIDIA's latest tagged 10-Q (quarter ended 2026-07-26) was added by hand.

Analysis helpers:
- `score.py` and `score_hidden.py`: score an extractor with the grader's rules.
- `locate.py`: finds where each true value is printed, for error analysis.
- `ixfacts.py`: dumps the tagged facts of a filing.

`filings.json` maps each file name to its company and period. It also marks the canaries.

These scripts originally ran from a scratch folder and still have scratch-folder paths in their usage lines. The SEC asks automated clients to send a descriptive User-Agent; set your own contact in the `UA` strings before running them.
