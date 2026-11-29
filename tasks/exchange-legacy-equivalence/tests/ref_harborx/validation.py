"""Order entry and amendment checks."""
from __future__ import annotations

from .model import BUY, FOK, IOC, LIMIT, MARKET, RESTING_TIFS, STOP_LIMIT
from .session import CALL, CONTINUOUS, entry_gate
from .stops import should_trigger


class OrderValidator:
    def __init__(self, venue):
        self.venue = venue

    # -- new orders -------------------------------------------------------
    def check_new(self, order):
        """Reject reason for a new order, or None if it is acceptable."""
        venue = self.venue
        inst = venue.config.instruments.get(order.symbol)
        if inst is None:
            return "unknown_symbol"
        if order.id in venue.used_ids:
            return "duplicate_id"
        phase = venue.sessions.phase(order.symbol)
        gate = entry_gate(phase)
        if gate:
            return gate
        if not self._qty_ok(inst, order.qty):
            return "bad_qty"
        if not self._prices_ok(inst, order):
            return "bad_price"
        if not self._tif_ok(order):
            return "bad_tif"
        if not self._flags_ok(inst, order):
            return "bad_flags"
        if phase == CALL and (order.kind == MARKET or order.tif in (IOC, FOK) or order.post_only):
            return "call_phase"
        if order.kind in (LIMIT, STOP_LIMIT) and self._outside_band(inst, order.price):
            return "price_band"
        reason = venue.risk.check_new(order)
        if reason:
            return reason
        if order.is_stop:
            last = venue.stats[order.symbol].last
            if last is not None and should_trigger(order.side, order.stop_price, last):
                return "stop_would_trigger"
        if order.post_only and phase == CONTINUOUS and self._crosses_book(order.symbol, order.side, order.price):
            return "would_cross"
        return None

    def _qty_ok(self, inst, qty):
        return qty > 0 and qty % inst.lot == 0 and qty <= inst.max_qty

    def _prices_ok(self, inst, order):
        if order.kind in (LIMIT, STOP_LIMIT):
            if order.price <= 0 or order.price % inst.tick:
                return False
        if order.is_stop:
            if order.stop_price <= 0 or order.stop_price % inst.tick:
                return False
        return True

    def _tif_ok(self, order):
        if order.kind == MARKET:
            return order.tif in (IOC, FOK)
        if order.is_stop:
            return order.tif in RESTING_TIFS
        return True

    def _flags_ok(self, inst, order):
        restable_limit = order.kind == LIMIT and order.tif in RESTING_TIFS
        if order.post_only and not restable_limit:
            return False
        if order.display is not None:
            if not restable_limit:
                return False
            if order.display <= 0 or order.display > order.qty or order.display % inst.lot:
                return False
        return True

    def _outside_band(self, inst, price):
        ref = self.venue.reference_price(inst.symbol)
        return abs(price - ref) > inst.band

    def _crosses_book(self, symbol, side, price):
        best = self.venue.books[symbol].opposite(side).best()
        if best is None:
            return False
        return price >= best.price if side == BUY else price <= best.price

    # -- amendments -------------------------------------------------------
    def check_amend(self, order, cmd):
        """Return (new_qty, new_price, reason); reason is None when the amendment is acceptable."""
        venue = self.venue
        if order is None:
            return None, None, "unknown_order"
        if order.state == "parked":
            return None, None, "not_amendable"
        phase = venue.sessions.phase(order.symbol)
        gate = entry_gate(phase)
        if gate:
            return None, None, gate
        inst = venue.config.instruments[order.symbol]
        qty = order.qty if cmd.get("qty") is None else cmd["qty"]
        price = order.price if cmd.get("price") is None else cmd["price"]
        if not self._qty_ok(inst, qty):
            return None, None, "bad_qty"
        if price <= 0 or price % inst.tick:
            return None, None, "bad_price"
        if price != order.price and self._outside_band(inst, price):
            return None, None, "price_band"
        if qty > order.qty and venue.risk.breaches_position(order.owner, order.symbol, order.side, qty - order.qty):
            return None, None, "position_limit"
        loses_priority = price != order.price or qty > order.qty
        if (order.post_only and loses_priority and phase == CONTINUOUS
                and self._crosses_book(order.symbol, order.side, price)):
            return None, None, "would_cross"
        return qty, price, None
