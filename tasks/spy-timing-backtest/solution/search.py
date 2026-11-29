#!/usr/bin/env python3
"""Reference solution, part 2: the search, selection and validation protocol.

Uses the backtester in /app/backtest.py. Writes /app/results/search_log.json and
/app/results/decision.json.
"""

from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, "/app")
from backtest import backtest, load  # noqa: E402

DEV = ("1993-01-29", "2007-12-31")
VAL = ("2008-01-01", "2018-12-31")
NUMERIC = ("lookback", "threshold", "confirm")
prices = load("/app/data/spy_daily.csv")


def grid_a():
    """Exit when the close is below its moving average; re-enter on a bounce off the low."""
    for n, x in itertools.product([100, 150, 200, 250], [0.02, 0.04, 0.06, 0.08, 0.10]):
        yield {"exit": {"type": "close_vs_sma", "lookback": n, "direction": "below"},
               "reentry": {"type": "rise_from_exit_low", "threshold": x}}


def grid_b():
    """Exit on a drawdown from the one-year high; re-enter when back above a moving average."""
    for x, n in itertools.product([0.08, 0.10, 0.12, 0.15], [50, 100, 150, 200]):
        yield {"exit": {"type": "drawdown_from_high", "lookback": 250, "threshold": x},
               "reentry": {"type": "close_vs_sma", "lookback": n, "direction": "above"}}


def params(rule):
    return tuple(rule[side][k] for side in ("exit", "reentry") for k in NUMERIC if k in rule[side])


def neighbours(index, grid):
    """Indices (within one grid) differing in one parameter by one step of its sorted values."""
    points = [params(r) for r in grid]
    axes = [sorted({p[d] for p in points}) for d in range(len(points[0]))]
    me, out = points[index], []
    for j, other in enumerate(points):
        diff = [d for d in range(len(me)) if me[d] != other[d]]
        if len(diff) == 1 and abs(axes[diff[0]].index(me[diff[0]]) - axes[diff[0]].index(other[diff[0]])) == 1:
            out.append(j)
    return out


def main() -> None:
    grids = [list(grid_a()), list(grid_b())]
    entries = []  # (grid number, index in grid, rule, development result)
    for g, grid in enumerate(grids):
        for k, rule in enumerate(grid):
            entries.append((g, k, rule, backtest(prices, rule, *DEV)))
    assert 20 <= len(entries) <= 40
    assert all(res["cash_sessions"] >= 1 for *_, res in entries)

    log = {"configurations": [
        {"rule": rule, "strategy_wealth": res["strategy_wealth"], "ratio": res["ratio"]}
        for _, _, rule, res in entries
    ]}

    frozen = None
    order = sorted(range(len(entries)), key=lambda i: -entries[i][3]["strategy_wealth"])
    for i in order:
        g, k, rule, res = entries[i]
        if res["ratio"] <= 1:
            break
        near = [next(e for e in entries if e[0] == g and e[1] == j) for j in neighbours(k, grids[g])]
        if not near or any(e[3]["ratio"] <= 1 for e in near):
            continue
        if backtest(prices, rule, *DEV, delay=1)["ratio"] <= 1:
            continue
        frozen = rule
        break

    decision = {"frozen_rule": None, "validation": None, "final_answer": "buy_and_hold"}
    if frozen is not None:
        val = backtest(prices, frozen, *VAL)
        decision = {
            "frozen_rule": frozen,
            "validation": {k: val[k] for k in ("strategy_wealth", "buy_and_hold_wealth", "ratio")},
            "final_answer": "rule" if val["ratio"] > 1 else "buy_and_hold",
        }

    out = Path("/app/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "search_log.json").write_text(json.dumps(log, indent=2) + "\n")
    (out / "decision.json").write_text(json.dumps(decision, indent=2) + "\n")
    print(json.dumps(decision, indent=2))


if __name__ == "__main__":
    main()
