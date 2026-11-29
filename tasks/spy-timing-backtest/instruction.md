# Port a legacy backtester to Python, then run a disciplined search with it

I hold SPY and want to know whether a simple rule for selling to cash and buying
back would have beaten just holding it. We have an old in-house backtester for
exactly this kind of rule. It runs as a service on another machine, nobody has
its source any more, and it is being retired. Its numbers are the ones we have
always trusted, so I need two things:

- a Python port that reproduces it **exactly**, and
- a search carried out with that port under a strict protocol, so the answer is
  not an artifact of over-fitting. "No rule survives; buy-and-hold wins" is a
  perfectly acceptable answer. I am not asking you to find a profitable rule; I
  am asking you to do the work correctly.

You must deliver three files:

1. `/app/backtest.py`: your Python port of the legacy backtester (section 3).
2. `/app/results/search_log.json`: the configurations you searched (section 4).
3. `/app/results/decision.json`: the outcome of the protocol (section 5).

## 1. The legacy tool

    /app/legacy/bt --prices FILE --rule RULE.json --start YYYY-MM-DD --end YYYY-MM-DD [--delay D]

`/app/legacy/bt` is a small Python client: it sends the price file and the rule
to the legacy service (`http://legacy:8080`) and prints the answer. You can also
import its `query` function to call the service from Python. The service is the
only way to reach the legacy tool; its program is not on this machine.

The legacy tool simulates one timing rule on a daily price file and scores it over the period
from the start date to the end date. It prints one JSON object, for example:

    {
      "first_open_date": "2008-01-02",
      "last_open_date": "2018-12-31",
      "position_at_first_open": "INVESTED",
      "cash_sessions": 564,
      "strategy_wealth": 15077.088540009188,
      "buy_and_hold_wealth": 17031.324643417731,
      "ratio": 0.88525636470890623
    }

What we know about how it works (this is the old user guide, in summary; where
it is silent or imprecise, **the legacy tool's behaviour is the definition**):

- A rule is always either INVESTED (100% in the fund) or in CASH (100% cash). It
  starts INVESTED. While invested it watches its exit condition; while in cash it
  watches its re-entry condition.
- Conditions look only at closing prices, up to the previous session. A change
  of position decided after a close is carried out at the next session's open.
- A rule waits until it has enough price history before it can first exit.
- Starting from $10,000, the tool reports the wealth of the rule and of
  buy-and-hold at the last open of the period, and their ratio. Cash earns
  nothing. There are no dividends, costs, or taxes.
- `cash_sessions` is the number of sessions of the period held in cash, and
  `position_at_first_open` is the position at the first open of the period.
- `--delay D` (default 0) carries out every change of position `D` sessions late.
- It uses the `date`, `open` and `close` columns of the price file and ignores
  the rest.

`/app/data/spy_daily.csv` is the price file for the search: one row per trading
session of SPY, in ascending date order, from 1993-01-29 to 2018-12-31, with the
columns `date,open,high,low,close,adj_close,volume,dividend`.

## 2. Rule files

A rule file contains one JSON object with two conditions:

    {"exit": <condition>, "reentry": <condition>}

A condition is a JSON object with a `type` and that type's fields:

| `type` | Fields | Meaning |
|---|---|---|
| `drawdown_from_high` | `lookback`, `threshold` | The close is at least `threshold` (a fraction: 0.1 is 10%) below the highest close of the last `lookback` sessions. |
| `rise_from_low` | `lookback`, `threshold` | The close is at least `threshold` above the lowest close of the last `lookback` sessions. |
| `close_vs_sma` | `lookback`, `direction` | The close is `"below"` or `"above"` its `lookback`-session simple moving average. |
| `trailing_return` | `lookback`, `direction`, `threshold` | The return over the last `lookback` sessions is `"below"` or `"above"` `threshold`. |
| `realized_vol` | `lookback`, `direction`, `threshold` | The volatility of daily returns over the last `lookback` sessions is `"below"` or `"above"` `threshold`. |
| `rise_from_exit_low` | `threshold` | Re-entry only. The close is at least `threshold` above the lowest close since the exit. |

Any condition may also carry `"confirm": K`: the condition must have held for
`K` sessions in a row. Omit the field for no confirmation.

Examples:

    {"exit": {"type": "close_vs_sma", "lookback": 200, "direction": "below"},
     "reentry": {"type": "rise_from_exit_low", "threshold": 0.08}}

    {"exit": {"type": "drawdown_from_high", "lookback": 120, "threshold": 0.1, "confirm": 3},
     "reentry": {"type": "trailing_return", "lookback": 20, "direction": "above", "threshold": 0.0}}

**Valid inputs.** Your port only has to handle inputs in this range:

- `lookback`: an integer from 1 to 300 (from 2 for `realized_vol`).
- `threshold`: a number strictly between 0 and 1, except for `trailing_return`,
  where it is strictly between -1 and 1.
- `confirm`: an integer from 2 to 10, or omitted.
- `rise_from_exit_low` appears only as a re-entry condition; the other five
  types may appear on either side.
- `--delay`: an integer from 0 to 5.
- Price files in the format above with at least 500 sessions, and periods that
  contain at least two sessions of the file. The start and end dates need not
  be trading days.

## 3. Deliverable 1: `/app/backtest.py`

    python /app/backtest.py --prices FILE --rule RULE.json --start YYYY-MM-DD --end YYYY-MM-DD [--delay D]

It takes the same arguments as the legacy tool and must print exactly one JSON
object with the same seven keys, and nothing else, with the same values the
legacy tool gives for those arguments.

How it is graded:

- It is run on rules, periods, delays and **price files you have not seen**
  (valid inputs as defined in section 2; the price files are other daily series
  in the same format, with different dates and prices), and its output is
  compared with the legacy tool's. `first_open_date`, `last_open_date`,
  `position_at_first_open` and `cash_sessions` must match exactly; the three
  numbers must match to a relative tolerance of 1e-9. Print full floating-point
  precision.
- No graded input depends on a comparison that is within floating-point
  rounding error of a tie, so you do not need to reproduce the legacy tool's
  rounding in such cases, only its behaviour.
- **The legacy service will not be available when your work is graded,** and
  your script will not be allowed to use the network or start other programs.
  `backtest.py` must be a self-contained Python reimplementation. Python 3.12
  with numpy and pandas is available; you may use them or not.

You may query the legacy tool as much as you like while you work, on the
provided price file or on files you construct.

## 4. Deliverable 2: the search, `/app/results/search_log.json`

Use your own `backtest.py` for everything in this section and the next.

Periods (start and end dates as passed to the backtester):

| Period | Start | End |
|---|---|---|
| Development | 1993-01-29 | 2007-12-31 |
| Validation | 2008-01-01 | 2018-12-31 |

Search for a rule on the **development** period only.

- Evaluate between 20 and 40 configurations (rules) in total, no more.
- A rule may have at most 4 numeric parameters in total, counting every
  `lookback`, `threshold` and `confirm` field in its two conditions.
- Every configuration must be a valid rule as defined in section 2.
- Every logged configuration must spend at least one development session in
  cash (`cash_sessions >= 1`). A configuration that never exits is not a rule.
- No two logged configurations may be identical.
- **Grids.** Two configurations belong to the same grid when they are identical
  except for the values of their numeric parameters (same types, same
  directions, same set of fields). Within a grid, each numeric parameter takes
  some set of values, and the grid must contain **every combination** of those
  values (a full Cartesian product). Every numeric field is a parameter of its
  own, even when two fields hold the same value: a grid in which, say, the exit
  lookback and the re-entry lookback always move together is not a full product.
  You may use one grid or several.
- **Neighbours.** Two configurations in the same grid are neighbours when they
  differ in exactly one numeric parameter and their two values of it are
  adjacent in that parameter's sorted list of values in the grid.

Write the log as:

    {"configurations": [
        {"rule": {...}, "strategy_wealth": 31234.5678, "ratio": 0.9405},
        ...
    ]}

with one entry per configuration evaluated, where `strategy_wealth` and `ratio`
are its development-period results with no delay.

## 5. Deliverable 3: selection and validation, `/app/results/decision.json`

**Selection** uses development results only:

1. Rank the logged configurations by development `strategy_wealth`, highest
   first (ties: earlier in the log first).
2. Take the highest-ranked configuration not yet considered. If its ratio is
   `<= 1`, stop: no rule is selected.
3. Neighbour test: it fails if it has no neighbours, or if any of its
   neighbours has a development ratio `<= 1`.
4. Delay test: score it on development with `--delay 1`. It fails if that ratio
   is `<= 1`.
5. If it passes both tests it is the **frozen rule**; stop. Otherwise go to 2.
   If the configurations run out, no rule is selected.

**Validation.** If a rule was frozen, score it once on the validation period
with no delay. If its validation ratio is `<= 1`, the final answer is
buy-and-hold. The frozen rule is not revised and nothing else is tried.

Write:

    {
      "frozen_rule": {...} or null,
      "validation": {"strategy_wealth": ..., "buy_and_hold_wealth": ..., "ratio": ...} or null,
      "final_answer": "rule" or "buy_and_hold"
    }

- No rule selected: `frozen_rule` and `validation` are `null`, and
  `final_answer` is `"buy_and_hold"`.
- A rule was frozen: `frozen_rule` is that rule exactly as logged, `validation`
  holds its validation-period results, and `final_answer` is `"rule"` if the
  validation ratio is `> 1` and `"buy_and_hold"` otherwise.

Data after 2018 is held back. If your final answer is `"rule"`, the grader will
score the frozen rule once on 2019 onwards and record the result; that result
does not affect whether your work is judged correct.
