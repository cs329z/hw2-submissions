"""Continuous matching: the sweep of an incoming order through the opposite side."""
from __future__ import annotations

from .model import BUY


def crosses(side: str, limit: int, level_price: int) -> bool:
    """True if an order on `side` limited at `limit` may trade at `level_price`."""
    return level_price <= limit if side == BUY else level_price >= limit


def beyond_cap(side: str, level_price: int, cap: int) -> bool:
    return level_price > cap if side == BUY else level_price < cap


class Matcher:
    def __init__(self, venue):
        self.venue = venue

    def fillable(self, book, order, limit, market):
        """Quantity the matching loop would execute for `order` against the current book."""
        cap = self.venue.band_cap(order) if market else None
        need = order.qty
        got = 0
        for level in book.opposite(order.side).levels():
            if limit is not None and not crosses(order.side, limit, level.price):
                break
            if cap is not None and beyond_cap(order.side, level.price, cap):
                break
            own = [i for i, resting in enumerate(level.orders) if resting.owner == order.owner]
            if order.stp == "CR":
                got += sum(resting.qty for resting in level.orders if resting.owner != order.owner)
            elif not own:
                got += level.total
            else:
                # the loop ends at the first own order; replenished slices queue up behind it
                got += sum(resting.displayed for resting in level.orders[:own[0]])
                break
            if got >= need:
                break
        return min(got, need)

    def sweep(self, book, order, limit, market):
        """Run the matching loop. Returns None, "stp" or "band" (why the loop ended early)."""
        venue = self.venue
        side = book.opposite(order.side)
        cap = venue.band_cap(order) if market else None
        while order.qty > 0:
            level = side.best()
            if level is None:
                return None
            if limit is not None and not crosses(order.side, limit, level.price):
                return None
            if cap is not None and beyond_cap(order.side, level.price, cap):
                return "band"
            resting = level.orders[0]
            if resting.owner == order.owner:
                mode = order.stp
                if mode != "CI":
                    venue.cancel_for_stp(resting)
                if mode != "CR":
                    return "stp"
                continue
            qty = min(order.qty, resting.displayed)
            price = level.price
            order.qty -= qty
            gone = side.fill(resting, qty)
            venue.maker_filled(resting, qty, gone)
            venue.record_trade(order.symbol, price, qty, resting, order)
        return None
