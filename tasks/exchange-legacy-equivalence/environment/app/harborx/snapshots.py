"""Venue snapshots for fail-over."""
from __future__ import annotations

from dataclasses import asdict

from .model import Order

FORMAT = 1


def dump(venue) -> dict:
    """Everything a standby needs to carry on exactly where this venue is."""
    books = {}
    for symbol in venue.symbols:
        book = venue.books[symbol]
        books[symbol] = [asdict(order) for order in sorted(book.all_orders(), key=lambda o: o.arrival)]
    return {
        "format": FORMAT,
        "phases": {symbol: venue.sessions.phase(symbol) for symbol in venue.symbols},
        "books": books,
        "stops": [asdict(order) for order in sorted(venue.stops.orders(), key=lambda o: o.id)],
        "stats": {symbol: venue.stats[symbol].state() for symbol in venue.symbols},
        "accounts": venue.ledger.state(),
    }


def load(venue, data: dict) -> None:
    """Fill a freshly created venue from a snapshot."""
    for symbol, phase in data["phases"].items():
        venue.sessions.set(symbol, phase)
    for symbol, orders in data["books"].items():
        for fields in orders:
            venue._rest(Order(**fields))
    stops = [Order(**fields) for fields in data["stops"]]
    venue.stops.load(stops)
    for order in stops:
        venue._track(order)
    venue.used_ids = set(venue.open)
    for symbol, state in data["stats"].items():
        venue.stats[symbol].load(state)
    venue.ledger.load(data["accounts"])
