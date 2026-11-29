"""Pre-trade risk limits."""
from __future__ import annotations

from collections import defaultdict

from .model import BUY, RESTING_TIFS, SELL


class RiskManager:
    """Tracks, per owner, the number of open orders and the open quantity per instrument and side."""

    def __init__(self, config, ledger):
        self.config = config
        self.ledger = ledger
        self._open_count = defaultdict(int)
        self._open_qty = defaultdict(int)       # (owner, symbol, side) -> remaining quantity

    def open_orders(self, owner: str) -> int:
        return self._open_count[owner]

    def open_qty(self, owner: str, symbol: str, side: str) -> int:
        return self._open_qty[(owner, symbol, side)]

    # -- checks ---------------------------------------------------------
    def check_new(self, order):
        limits = self.config.limits_for(order.owner)
        if order.tif in RESTING_TIFS and self._open_count[order.owner] >= limits.max_open_orders:
            return "order_limit"
        if self.breaches_position(order.owner, order.symbol, order.side, order.qty):
            return "position_limit"
        return None

    def breaches_position(self, owner: str, symbol: str, side: str, qty: int) -> bool:
        """Would `qty` more on `side` push the worst-case position beyond the limit?"""
        limits = self.config.limits_for(owner)
        position = self.ledger.account(owner).positions[symbol]
        if side == BUY:
            worst = position + self._open_qty[(owner, symbol, BUY)] + qty
        else:
            worst = -position + self._open_qty[(owner, symbol, SELL)] + qty
        return worst > limits.max_position

    # -- bookkeeping ----------------------------------------------------
    def on_open(self, order) -> None:
        self._open_count[order.owner] += 1
        self._open_qty[(order.owner, order.symbol, order.side)] += order.qty

    def on_fill(self, order, qty: int) -> None:
        self._open_qty[(order.owner, order.symbol, order.side)] -= qty

    def on_resize(self, order, old_qty: int) -> None:
        self._open_qty[(order.owner, order.symbol, order.side)] += order.qty - old_qty

    def on_close(self, order) -> None:
        self._open_count[order.owner] -= 1
        self._open_qty[(order.owner, order.symbol, order.side)] -= order.qty
