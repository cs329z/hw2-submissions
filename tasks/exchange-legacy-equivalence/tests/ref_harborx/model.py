"""Order model shared by all components."""
from __future__ import annotations

from dataclasses import dataclass

BUY, SELL = "buy", "sell"
LIMIT, MARKET, STOP, STOP_LIMIT = "limit", "market", "stop", "stop_limit"
GTC, DAY, IOC, FOK = "GTC", "DAY", "IOC", "FOK"
RESTING_TIFS = (GTC, DAY)
STOP_KINDS = (STOP, STOP_LIMIT)


@dataclass
class Order:
    id: str
    owner: str
    symbol: str
    side: str
    kind: str
    qty: int                        # remaining quantity (displayed + hidden)
    price: int | None = None
    stop_price: int | None = None
    tif: str = GTC
    post_only: bool = False
    display: int | None = None      # iceberg peak size, None for plain orders
    stp: str = "CR"
    arrival: int = 0                # position in acceptance order
    displayed: int = 0              # quantity currently visible in the book
    state: str = "new"              # new | resting | parked | done

    @property
    def reserve(self) -> int:
        return self.qty - self.displayed

    @property
    def is_stop(self) -> bool:
        return self.kind in STOP_KINDS

    def visible_slice(self) -> int:
        """Quantity to show when the order joins a book."""
        if self.display is None:
            return self.qty
        return min(self.display, self.qty)


def order_from_command(cmd: dict) -> Order:
    kind = cmd["kind"]
    return Order(
        id=cmd["id"],
        owner=cmd["owner"],
        symbol=cmd["symbol"],
        side=cmd["side"],
        kind=kind,
        qty=cmd["qty"],
        price=cmd.get("price") if kind in (LIMIT, STOP_LIMIT) else None,
        stop_price=cmd.get("stop_price") if kind in STOP_KINDS else None,
        tif=cmd.get("tif") or GTC,
        post_only=bool(cmd.get("post_only")),
        display=cmd.get("display"),
        stp=cmd.get("stp") or "CR",
    )
