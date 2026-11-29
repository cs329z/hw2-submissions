"""Market data: day statistics and quote / indicative publication."""
from __future__ import annotations

from . import events as ev


class SymbolStats:
    def __init__(self):
        self.last = None
        self.high = None
        self.low = None
        self.turnover = 0
        self.reset_day()

    def reset_day(self) -> None:
        self.open = None
        self.volume = 0
        self.trades = 0

    def on_trade(self, price: int, qty: int) -> None:
        self.last = price
        if self.open is None:
            self.open = price
        if self.high is None or price > self.high:
            self.high = price
        if self.low is None or price < self.low:
            self.low = price
        self.volume += qty
        self.trades += 1
        self.turnover += price * qty

    def vwap(self):
        if not self.volume:
            return None
        return round(self.turnover / self.volume)

    def view(self, symbol: str) -> dict:
        return ev.stats(symbol, self.last, self.open, self.high, self.low, self.volume, self.trades, self.vwap())

    def state(self) -> list:
        return [self.last, self.open, self.high, self.low, self.volume, self.trades, self.vwap()]

    def load(self, state: list) -> None:
        self.last, self.open, self.high, self.low, self.volume, self.trades, vwap = state
        self.turnover = (vwap or 0) * self.volume


class QuoteBoard:
    """Remembers what was last published per instrument and emits only changes."""

    def __init__(self, symbols):
        self._quotes = {symbol: None for symbol in symbols}
        self._indicatives = {symbol: None for symbol in symbols}

    def update(self, symbol: str, quote, indicative) -> list[dict]:
        """`quote` is the BBO while the instrument trades continuously, else None;
        `indicative` is (price, qty) during a call, else None."""
        out = []
        if quote is None:
            self._quotes[symbol] = None
        elif self._quotes[symbol] is None or (quote[0], quote[2]) != self._quotes[symbol]:
            self._quotes[symbol] = (quote[0], quote[2])     # publish when the best prices move
            out.append(ev.quote(symbol, *quote))
        if indicative is not None and indicative[0] != (self._indicatives[symbol] or (None, 0))[0]:
            self._indicatives[symbol] = indicative
            out.append(ev.indicative(symbol, *indicative))
        return out
