"""Reference backtester used by the verifier. Pure standard library.

It follows instruction.md literally and favours clarity over speed. Besides
the result it reports the smallest relative margin of any comparison it made,
so the verifier can recognise knife-edge cases in which two correct
implementations could legitimately disagree because of floating-point rounding.
"""

from __future__ import annotations

import csv
import math

INVESTED, CASH = "INVESTED", "CASH"
START_WEALTH = 10_000.0

# Number of earlier closes a base condition needs before close s (0-indexed).
NEEDS = {
    "drawdown_from_high": lambda n: n - 1,
    "rise_from_low": lambda n: n - 1,
    "close_vs_sma": lambda n: n - 1,
    "trailing_return": lambda n: n,
    "realized_vol": lambda n: n,
    "rise_from_exit_low": lambda n: 0,
}


def load_prices(path: str) -> tuple[list[str], list[float], list[float]]:
    """Dates, raw opens and raw closes. Adjusted close and dividends are ignored."""
    dates, opens, closes = [], [], []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            dates.append(row["date"])
            opens.append(float(row["open"]))
            closes.append(float(row["close"]))
    return dates, opens, closes


class Engine:
    def __init__(self, dates: list[str], opens: list[float], closes: list[float]):
        self.dates, self.opens, self.closes = dates, opens, closes
        self.margin = math.inf  # smallest relative margin of any comparison made

    # -- comparisons, with margin tracking ---------------------------------
    def _compare(self, lhs: float, op: str, rhs: float) -> bool:
        scale = max(abs(lhs), abs(rhs), 1e-12)
        self.margin = min(self.margin, abs(lhs - rhs) / scale)
        return {"<=": lhs <= rhs, ">=": lhs >= rhs, "<": lhs < rhs, ">": lhs > rhs}[op]

    def _directed(self, value: float, direction: str, threshold: float) -> bool:
        return self._compare(value, "<" if direction == "below" else ">", threshold)

    # -- base conditions that depend only on the close series --------------
    def base(self, cond: dict, s: int) -> bool:
        """Base condition at close s. Caller guarantees it is defined there."""
        c, kind = self.closes, cond["type"]
        n = cond.get("lookback")
        if kind == "drawdown_from_high":
            return self._compare(c[s], "<=", (1 - cond["threshold"]) * max(c[s - n + 1 : s + 1]))
        if kind == "rise_from_low":
            return self._compare(c[s], ">=", (1 + cond["threshold"]) * min(c[s - n + 1 : s + 1]))
        if kind == "close_vs_sma":
            sma = sum(c[s - n + 1 : s + 1]) / n
            return self._directed(c[s], cond["direction"], sma)
        if kind == "trailing_return":
            return self._directed(c[s] / c[s - n] - 1, cond["direction"], cond["threshold"])
        if kind == "realized_vol":
            rets = [c[k] / c[k - 1] - 1 for k in range(s - n + 1, s + 1)]
            mean = sum(rets) / n
            sd = math.sqrt(sum((r - mean) ** 2 for r in rets) / (n - 1))
            return self._directed(sd, cond["direction"], cond["threshold"])
        raise ValueError(f"unknown condition type: {kind}")

    @staticmethod
    def first_defined(cond: dict) -> int:
        """First close index at which the (confirmed) condition is defined."""
        return NEEDS[cond["type"]](cond.get("lookback", 0)) + cond.get("confirm", 1) - 1

    def confirmed(self, cond: dict, s: int) -> bool:
        """Stateless condition with confirmation; False while undefined."""
        k = cond.get("confirm", 1)
        if s < self.first_defined(cond):
            return False
        return all(self.base(cond, j) for j in range(s - k + 1, s + 1))

    # -- the two-state machine ----------------------------------------------
    def positions(self, rule: dict, delay: int = 0) -> list[str]:
        """Position held over each session of the file (index 0 = first row)."""
        c, n = self.closes, len(self.closes)
        exit_c, re_c = rule["exit"], rule["reentry"]
        warm = max(self.first_defined(exit_c), self.first_defined(re_c))
        pos = [INVESTED] * n
        state = INVESTED
        low, streak = math.inf, 0  # only used by rise_from_exit_low
        for i in range(1, n):
            s = i - 1  # the decision for open i uses closes up to s
            if state == INVESTED:
                if s >= warm and self.confirmed(exit_c, s):
                    state, low, streak = CASH, math.inf, 0
            elif re_c["type"] == "rise_from_exit_low":
                low = min(low, c[s])  # closes of sessions spent in cash so far
                hit = self._compare(c[s], ">=", (1 + re_c["threshold"]) * low)
                streak = streak + 1 if hit else 0
                if streak >= re_c.get("confirm", 1):
                    state = INVESTED
            elif self.confirmed(re_c, s):
                state = INVESTED
            pos[i] = state
        if delay:
            pos = [INVESTED] * delay + pos[: n - delay]
        return pos

    def run(self, rule: dict | None, start: str, end: str, delay: int = 0) -> dict:
        """Score one window. rule=None means buy-and-hold."""
        d, o = self.dates, self.opens
        a = next(i for i, x in enumerate(d) if x >= start)
        b = max(i for i, x in enumerate(d) if x <= end)
        pos = self.positions(rule, delay) if rule else [INVESTED] * len(d)
        wealth, cash_sessions = START_WEALTH, 0
        for i in range(a, b):
            if pos[i] == INVESTED:
                wealth *= o[i + 1] / o[i]
            else:
                cash_sessions += 1
        buy_and_hold = START_WEALTH * o[b] / o[a]
        return {
            "first_open_date": d[a],
            "last_open_date": d[b],
            "position_at_first_open": pos[a],
            "cash_sessions": cash_sessions,
            "strategy_wealth": wealth,
            "buy_and_hold_wealth": buy_and_hold,
            "ratio": wealth / buy_and_hold,
        }
