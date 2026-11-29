"""Call auction price discovery."""
from __future__ import annotations


def _size(level) -> int:
    """Quantity a price level contributes to an auction."""
    return level.total


def indicative(book, ref_price: int) -> tuple:
    """(price, quantity) of the auction if it were uncrossed now, or (None, 0).

    One pass over the price levels: executable buy volume accumulates from the highest bid
    downwards, executable sell volume from the lowest ask upwards.
    """
    top_bid, top_ask = book.bids.best(), book.asks.best()
    if top_bid is None or top_ask is None or top_bid.price < top_ask.price:
        return (None, 0)
    bids, asks = book.bids.levels(), book.asks.levels()
    prices = sorted({level.price for level in bids} | {level.price for level in asks})
    buy_at = {}
    running, i = 0, 0
    for price in reversed(prices):
        while i < len(bids) and bids[i].price >= price:
            running += _size(bids[i])
            i += 1
        buy_at[price] = running
    best_key = None
    best = (None, 0)
    running, i = 0, 0
    for price in prices:
        while i < len(asks) and asks[i].price <= price:
            running += _size(asks[i])
            i += 1
        buy, sell = buy_at[price], running
        matched = min(buy, sell)
        if matched == 0:
            continue
        key = (
            -matched,
            abs(buy - sell),
            abs(price - ref_price),
            -price,
        )
        if best_key is None or key < best_key:
            best_key = key
            best = (price, matched)
    return best


def eligible(book, price: int) -> tuple[list, list]:
    """Orders that take part in an uncross at `price`, each side in priority order."""
    buys = [order for order in book.bids.orders() if order.price >= price]
    sells = [order for order in book.asks.orders() if order.price <= price]
    return buys, sells
