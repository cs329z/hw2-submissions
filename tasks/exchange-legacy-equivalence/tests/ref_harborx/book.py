"""Price-time priority order book for one instrument."""
from __future__ import annotations

import bisect

from .model import BUY, SELL, Order


class PriceLevel:
    """All resting orders at one price, front of the queue first."""

    __slots__ = ("price", "orders", "visible", "total")

    def __init__(self, price: int):
        self.price = price
        self.orders: list[Order] = []
        self.visible = 0            # running sum of the displayed quantities
        self.total = 0              # running sum of the remaining quantities


class BookSide:
    def __init__(self, side: str):
        self.side = side
        self._levels: dict[int, PriceLevel] = {}
        self._prices: list[int] = []        # ascending
        self.version = 0                    # bumped by every change, lets readers skip recomputation

    def best(self) -> PriceLevel | None:
        if not self._prices:
            return None
        return self._levels[self._prices[-1] if self.side == BUY else self._prices[0]]

    def levels(self) -> list[PriceLevel]:
        """Levels in priority order (best price first)."""
        prices = reversed(self._prices) if self.side == BUY else self._prices
        return [self._levels[price] for price in prices]

    def orders(self) -> list[Order]:
        """All resting orders in price-time priority."""
        return [order for level in self.levels() for order in level.orders]

    def add(self, order: Order) -> None:
        """Queue an order at the back of its price level."""
        level = self._levels.get(order.price)
        if level is None:
            level = self._levels[order.price] = PriceLevel(order.price)
            bisect.insort(self._prices, order.price)
        level.orders.append(order)
        level.visible += order.displayed
        level.total += order.qty
        self.version += 1

    def remove(self, order: Order) -> None:
        level = self._levels[order.price]
        level.orders.remove(order)
        level.visible -= order.displayed
        level.total -= order.qty
        self._drop_if_empty(level)
        self.version += 1

    def fill(self, order: Order, qty: int) -> bool:
        """Execute `qty` of a resting order. Returns True when the order has left the book."""
        level = self._levels[order.price]
        order.qty -= qty
        order.displayed -= qty
        level.visible -= qty
        level.total -= qty
        self.version += 1
        if order.qty == 0:
            level.orders.remove(order)
            self._drop_if_empty(level)
            return True
        if order.displayed == 0:
            order.displayed = min(order.display, order.qty)
            level.orders.remove(order)
            level.orders.append(order)
            level.visible += order.displayed
        return False

    def take(self, order: Order, qty: int) -> None:
        """Execute `qty` of an order in an auction; its displayed slice is settled afterwards."""
        level = self._levels[order.price]
        order.qty -= qty
        level.total -= qty
        self.version += 1

    def resize(self, order: Order, qty: int) -> None:
        """Reduce a resting order in place; the hidden part is given up first."""
        level = self._levels[order.price]
        before = order.displayed
        level.total -= order.qty - qty
        order.qty = qty
        order.displayed = min(order.displayed, qty)
        level.visible -= before - order.displayed
        self.version += 1

    def reslice(self, order: Order) -> None:
        """Recompute the displayed part of an order that stays where it is."""
        level = self._levels[order.price]
        before = order.displayed
        order.displayed = order.visible_slice()
        level.visible += order.displayed - before
        self.version += 1

    def _drop_if_empty(self, level: PriceLevel) -> None:
        if not level.orders:
            del self._levels[level.price]
            self._prices.remove(level.price)


class OrderBook:
    def __init__(self, symbol: str):
        self.symbol = symbol
        self.bids = BookSide(BUY)
        self.asks = BookSide(SELL)

    @property
    def version(self) -> int:
        return self.bids.version + self.asks.version

    def side(self, side: str) -> BookSide:
        return self.bids if side == BUY else self.asks

    def opposite(self, side: str) -> BookSide:
        return self.asks if side == BUY else self.bids

    def add(self, order: Order) -> None:
        self.side(order.side).add(order)

    def remove(self, order: Order) -> None:
        self.side(order.side).remove(order)

    def all_orders(self) -> list[Order]:
        return self.bids.orders() + self.asks.orders()

    def bbo(self) -> tuple:
        bid, ask = self.bids.best(), self.asks.best()
        return (
            bid.price if bid else None, bid.visible if bid else 0,
            ask.price if ask else None, ask.visible if ask else 0,
        )

    def depth(self, side: str) -> list[list[int]]:
        return [[level.price, level.visible, len(level.orders)] for level in self.side(side).levels()]
