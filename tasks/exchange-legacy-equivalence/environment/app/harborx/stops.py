"""Parked stop orders."""
from __future__ import annotations

import bisect

from .model import BUY, SELL, Order


def should_trigger(side: str, stop_price: int, price: int) -> bool:
    if side == BUY:
        return price >= stop_price
    return price <= stop_price


class StopBook:
    """Parked stops, plus an index by stop price so that a trade only looks at the stops it can trigger."""

    def __init__(self):
        self._parked: dict[str, Order] = {}     # acceptance order
        self._index: dict[tuple, list] = {}     # (symbol, side) -> sorted [(stop_price, arrival, id)]

    @staticmethod
    def _key(order: Order) -> tuple:
        return (order.stop_price, order.arrival, order.id)

    def park(self, order: Order) -> None:
        self._parked[order.id] = order
        bisect.insort(self._index.setdefault((order.symbol, order.side), []), self._key(order))

    def remove(self, order_id: str) -> None:
        order = self._parked.pop(order_id)
        keys = self._index[(order.symbol, order.side)]
        del keys[bisect.bisect_left(keys, self._key(order))]

    def load(self, orders) -> None:
        """Take over a list of parked stops (in acceptance order) from a snapshot."""
        self._parked = {order.id: order for order in orders}

    def orders(self) -> list[Order]:
        return list(self._parked.values())

    def ids(self, symbol: str) -> list[str]:
        return [o.id for o in sorted((o for o in self._parked.values() if o.symbol == symbol), key=lambda o: o.stop_price)]

    def collect_triggered(self, symbol: str, price: int) -> list[Order]:
        """Remove and return the stops of `symbol` that trigger at `price`, in acceptance order."""
        hit = []
        buys = self._index.get((symbol, BUY))
        if buys and buys[0][0] <= price:                    # buy stops with stop_price <= price
            cut = bisect.bisect_left(buys, (price + 1,))
            hit += buys[:cut]
            del buys[:cut]
        sells = self._index.get((symbol, SELL))
        if sells and sells[-1][0] >= price:                 # sell stops with stop_price >= price
            cut = bisect.bisect_left(sells, (price + 1,))
            hit += sells[cut:]
            del sells[cut:]
        if not hit:
            return hit
        return [self._parked.pop(key[2]) for key in hit]
