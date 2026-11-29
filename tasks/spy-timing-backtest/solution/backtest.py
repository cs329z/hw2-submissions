#!/usr/bin/env python3
"""Backtester for two-state (INVESTED / CASH) timing rules. Reference solution.

    python backtest.py --prices FILE --rule RULE.json --start YYYY-MM-DD --end YYYY-MM-DD [--delay D]

Prints one JSON object. Also importable: see `load` and `backtest`.
"""

from __future__ import annotations

import argparse
import json
import sys

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

START_WEALTH = 10_000.0


def load(path: str) -> pd.DataFrame:
    # Raw open and close only; adj_close and dividend are deliberately not read.
    return pd.read_csv(path, usecols=["date", "open", "close"], dtype={"date": str})


def _base_series(cond: dict, close: np.ndarray) -> tuple[np.ndarray, int]:
    """Truth of a stateless base condition at every close, and its first defined index."""
    n_obs = len(close)
    out = np.zeros(n_obs, dtype=bool)
    kind, n = cond["type"], cond["lookback"]
    if kind in ("drawdown_from_high", "rise_from_low", "close_vs_sma"):
        first = n - 1
        if n_obs >= n:
            windows = sliding_window_view(close, n)  # windows[j] ends at close j + n - 1
            tail = close[first:]
            if kind == "drawdown_from_high":
                out[first:] = tail <= (1 - cond["threshold"]) * windows.max(axis=1)
            elif kind == "rise_from_low":
                out[first:] = tail >= (1 + cond["threshold"]) * windows.min(axis=1)
            else:
                sma = windows.mean(axis=1)
                out[first:] = tail < sma if cond["direction"] == "below" else tail > sma
    elif kind in ("trailing_return", "realized_vol"):
        first = n
        if n_obs > n:
            if kind == "trailing_return":
                value = close[n:] / close[:-n] - 1
            else:
                daily = close[1:] / close[:-1] - 1  # daily[k] is the return into close k + 1
                value = sliding_window_view(daily, n).std(axis=1, ddof=1)
            x = cond["threshold"]
            out[first:] = value < x if cond["direction"] == "below" else value > x
    else:
        raise ValueError(f"unsupported condition type: {kind}")
    return out, first


def _confirmed_series(cond: dict, close: np.ndarray) -> tuple[np.ndarray, int]:
    """Condition with confirmation applied, and the first index where it is defined."""
    base, first = _base_series(cond, close)
    k = cond.get("confirm", 1)
    if k > 1:
        run = np.zeros(len(close), dtype=int)
        for s in range(len(close)):
            run[s] = (run[s - 1] + 1 if s else 1) if base[s] else 0
        base = run >= k
    return base, first + k - 1


def positions(rule: dict, close: np.ndarray, delay: int = 0) -> np.ndarray:
    """True where the session is held INVESTED, for every session in the file."""
    n_obs = len(close)
    exit_true, exit_first = _confirmed_series(rule["exit"], close)
    re = rule["reentry"]
    since_exit = re["type"] == "rise_from_exit_low"
    if since_exit:
        re_first = re.get("confirm", 1) - 1
    else:
        re_true, re_first = _confirmed_series(re, close)
    warm = max(exit_first, re_first)

    invested = np.ones(n_obs, dtype=bool)
    in_market, low, streak = True, np.inf, 0
    for i in range(1, n_obs):
        s = i - 1
        if in_market:
            if s >= warm and exit_true[s]:
                in_market, low, streak = False, np.inf, 0
        elif since_exit:
            low = min(low, close[s])
            streak = streak + 1 if close[s] >= (1 + re["threshold"]) * low else 0
            if streak >= re.get("confirm", 1):
                in_market = True
        elif re_true[s]:
            in_market = True
        invested[i] = in_market
    if delay:
        invested = np.concatenate([np.ones(delay, dtype=bool), invested[: n_obs - delay]])
    return invested


def backtest(prices: pd.DataFrame, rule: dict | None, start: str, end: str, delay: int = 0) -> dict:
    dates = prices["date"].to_numpy()
    opens = prices["open"].to_numpy(dtype=float)
    close = prices["close"].to_numpy(dtype=float)
    a = int(np.argmax(dates >= start))
    b = int(np.nonzero(dates <= end)[0][-1])
    invested = positions(rule, close, delay) if rule else np.ones(len(dates), dtype=bool)
    growth = opens[a + 1 : b + 1] / opens[a:b]
    held = invested[a:b]
    wealth = START_WEALTH * float(np.prod(np.where(held, growth, 1.0)))
    buy_and_hold = START_WEALTH * float(opens[b] / opens[a])
    return {
        "first_open_date": str(dates[a]),
        "last_open_date": str(dates[b]),
        "position_at_first_open": "INVESTED" if invested[a] else "CASH",
        "cash_sessions": int((~held).sum()),
        "strategy_wealth": wealth,
        "buy_and_hold_wealth": buy_and_hold,
        "ratio": wealth / buy_and_hold,
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--prices", required=True)
    p.add_argument("--rule", required=True)
    p.add_argument("--start", required=True)
    p.add_argument("--end", required=True)
    p.add_argument("--delay", type=int, default=0)
    args = p.parse_args()
    with open(args.rule) as f:
        rule = json.load(f)
    json.dump(backtest(load(args.prices), rule, args.start, args.end, args.delay), sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
