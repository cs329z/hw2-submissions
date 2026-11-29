"""The venue: command dispatch and order life cycle."""
from __future__ import annotations

from collections import deque

from . import auction
from . import events as ev
from . import snapshots
from .accounts import Ledger
from .book import OrderBook
from .config import VenueConfig
from .fees import FeeEngine
from .marketdata import QuoteBoard, SymbolStats
from .matching import Matcher
from .model import BUY, DAY, FOK, IOC, MARKET, SELL, STOP, order_from_command
from .risk import RiskManager
from .session import CALL, CLOSED, CONTINUOUS, Sessions, entry_gate
from .stops import StopBook
from .validation import OrderValidator


class Exchange:
    """One venue. `process(command)` applies a command and returns the events it caused."""

    def __init__(self, config=None):
        self.config = VenueConfig.load(config)
        self.symbols = self.config.symbols
        self.books = {symbol: OrderBook(symbol) for symbol in self.symbols}
        self.sessions = Sessions(self.symbols)
        self.stats = {symbol: SymbolStats() for symbol in self.symbols}
        self.stops = StopBook()
        self.ledger = Ledger(self.symbols)
        self.fees = FeeEngine(self.config.fees)
        self.risk = RiskManager(self.config, self.ledger)
        self.board = QuoteBoard(self.symbols)
        self.matcher = Matcher(self)
        self.validator = OrderValidator(self)
        self.open = {}                  # id -> Order for every open order (resting or parked)
        self.by_owner = {}              # owner -> {id: Order}: the same orders, grouped for mass cancels
        self._published_at = {}         # symbol -> (phase, book version) at the last market data pass
        self.used_ids = set()
        self._arrivals = 0
        self._triggered = deque()
        self._events = []
        self._handlers = {
            "new": self._new,
            "cancel": self._cancel,
            "amend": self._amend,
            "mass_cancel": self._mass_cancel,
            "phase": self._phase,
        }

    # -- public API -------------------------------------------------------
    def process(self, command: dict) -> list[dict]:
        if command["type"] == "query":
            return [self._query(command)]
        self._events = events = []
        self._handlers[command["type"]](command)
        self._activate_stops()
        self._publish()
        return events

    def snapshot(self) -> dict:
        """The complete state of the venue as a JSON-serialisable value."""
        return snapshots.dump(self)

    @classmethod
    def restore(cls, config, data: dict) -> "Exchange":
        """A new venue that carries on from a snapshot taken with the same configuration."""
        venue = cls(config)
        snapshots.load(venue, data)
        return venue

    # -- helpers used by the other components -------------------------------
    def reference_price(self, symbol: str) -> int:
        last = self.stats[symbol].last
        return self.config.instruments[symbol].ref_price if last is None else last

    def band_cap(self, order) -> int:
        """Worst price a market order on this side may trade at, given the current reference price."""
        inst = self.config.instruments[order.symbol]
        ref = self.reference_price(order.symbol)
        return ref + inst.band if order.side == BUY else ref - inst.band + inst.tick

    def cancel_for_stp(self, resting) -> None:
        self.books[resting.symbol].remove(resting)
        del self.open[resting.id]
        self.by_owner[resting.owner].pop(resting.id, None)
        resting.state = "done"
        self._events.append(ev.canceled(resting.id, "stp", resting.qty))

    def maker_filled(self, resting, qty: int, gone: bool) -> None:
        if gone:
            self._untrack(resting)
            resting.state = "done"

    def record_trade(self, symbol: str, price: int, qty: int, maker, taker) -> None:
        notional = price * qty
        maker_acct = self.ledger.account(maker.owner)
        taker_acct = self.ledger.account(taker.owner)
        self.ledger.add_volume(taker.owner, notional)
        maker_fee = self.fees.maker_fee(taker_acct.volume, notional)
        taker_fee = self.fees.taker_fee(taker_acct.volume, notional)
        self.ledger.apply_fill(maker.owner, symbol, maker.side, price, qty, maker_fee)
        self.ledger.apply_fill(taker.owner, symbol, taker.side, price, qty, taker_fee)
        self.stats[symbol].on_trade(price, qty)
        self._events.append(ev.trade(symbol, price, qty, maker.id, taker.id, maker_fee, taker_fee))
        for stop in self.stops.collect_triggered(symbol, price):
            self._activate(stop)

    # -- order entry --------------------------------------------------------
    def _new(self, cmd: dict) -> None:
        order = order_from_command(cmd)
        reason = self.validator.check_new(order)
        if reason:
            self._events.append(ev.rejected(order.id, reason))
            return
        self._arrivals += 1
        order.arrival = self._arrivals
        self._events.append(ev.accepted(order.id))
        if order.is_stop:
            self._park(order)
            return
        self.used_ids.add(order.id)
        if self.sessions.phase(order.symbol) == CALL:
            self._rest(order)
        else:
            self._execute(order)

    def _execute(self, order) -> None:
        """Run an incoming order against the book and deal with what is left of it."""
        book = self.books[order.symbol]
        market = order.kind != "limit"
        limit = None if market else order.price
        if order.tif == FOK and self.matcher.fillable(book, order, limit) < order.qty:
            self._events.append(ev.canceled(order.id, "fok", order.qty))
            return
        outcome = self.matcher.sweep(book, order, limit, market)
        if order.qty == 0:
            return
        if outcome == "stp":
            self._events.append(ev.canceled(order.id, "stp", order.qty))
            return
        if market or order.tif in (IOC, FOK):
            self._events.append(ev.canceled(order.id, "band" if outcome == "band" else "ioc", order.qty))
            return
        self._rest(order)

    def _rest(self, order) -> None:
        order.displayed = order.visible_slice()
        order.state = "resting"
        self.books[order.symbol].add(order)
        self._track(order)

    def _park(self, order) -> None:
        order.state = "parked"
        self.stops.park(order)
        self.open[order.id] = order
        self.risk.on_open(order)

    def _track(self, order) -> None:
        """Enter an open order in the indexes and in the risk figures."""
        self.open[order.id] = order
        self.by_owner.setdefault(order.owner, {})[order.id] = order
        self.risk.on_open(order)

    def _untrack(self, order) -> None:
        del self.open[order.id]
        self.by_owner.get(order.owner, {}).pop(order.id, None)
        self.risk.on_close(order)

    def _withdraw(self, order) -> None:
        """Take an open order out of the market without executing it."""
        if order.state == "parked":
            self.stops.remove(order.id)
        else:
            self.books[order.symbol].remove(order)
        self._untrack(order)
        order.state = "done"

    # -- stops ----------------------------------------------------------------
    def _activate_stops(self) -> None:
        while self._triggered:
            self._activate(self._triggered.popleft())

    def _activate(self, stop) -> None:
        self._events.append(ev.triggered(stop.id))
        self._untrack(stop)
        stop.state = "new"
        self._execute(stop)

    # -- cancels ----------------------------------------------------------------
    def _cancel(self, cmd: dict) -> None:
        order = self.open.get(cmd["id"])
        if order is None:
            self._events.append(ev.rejected(cmd["id"], "unknown_order"))
            return
        gate = entry_gate(self.sessions.phase(order.symbol))
        if gate:
            self._events.append(ev.rejected(cmd["id"], gate))
            return
        self._withdraw(order)
        self._events.append(ev.canceled(order.id, "user", order.displayed or order.qty if order.display else order.qty))

    def _mass_cancel(self, cmd: dict) -> None:
        symbol = cmd.get("symbol")
        if symbol is not None and symbol not in self.books:
            self._events.append(ev.rejected(None, "unknown_symbol"))
            return
        owner = cmd["owner"]
        victims = [o for o in self.by_owner.get(owner, {}).values() if symbol in (None, o.symbol)]
        victims.sort(key=lambda o: o.arrival)
        for order in victims:
            self._withdraw(order)
            self._events.append(ev.canceled(order.id, "mass", order.qty))

    # -- amendments ---------------------------------------------------------------
    def _amend(self, cmd: dict) -> None:
        order = self.open.get(cmd["id"])
        new_qty, new_price, reason = self.validator.check_amend(order, cmd)
        if reason:
            self._events.append(ev.rejected(cmd["id"], reason))
            return
        book = self.books[order.symbol]
        # any change gives up the order's place in the queue
        if new_price == order.price and new_qty == order.qty:
            book.side(order.side).resize(order, new_qty)
            self._events.append(ev.amended(order.id, order.qty, order.price, "kept"))
            return
        book.remove(order)
        self._untrack(order)
        order.qty = new_qty
        order.price = new_price
        order.state = "new"
        self._events.append(ev.amended(order.id, new_qty, new_price, "lost"))
        self._rest(order)       # back of the queue at its new price

    # -- phases and auctions --------------------------------------------------------
    def _phase(self, cmd: dict) -> None:
        symbol, target = cmd["symbol"], cmd["to"]
        if symbol not in self.books:
            self._events.append(ev.rejected(None, "unknown_symbol"))
            return
        current = self.sessions.phase(symbol)
        if not self.sessions.allowed(current, target):
            self._events.append(ev.rejected(None, "bad_transition"))
            return
        uncross_price = None
        if current == CALL and target == CONTINUOUS:
            uncross_price = self._uncross(symbol)
        if target == CLOSED and current != "halted":
            self._expire_day_orders(symbol)
        if target == CLOSED:
            self.stats[symbol].reset_day()
        self.sessions.set(symbol, target)
        self._events.append(ev.phase(symbol, target))
        if uncross_price is not None:
            self._triggered.extend(self.stops.collect_triggered(symbol, uncross_price))

    def _uncross(self, symbol: str):
        book = self.books[symbol]
        price, qty = auction.indicative(book, self.reference_price(symbol))
        if price is not None:
            buys, sells = auction.eligible(book, price)
            i = j = 0
            traded = set()
            while i < len(buys) and j < len(sells):
                buy, sell = buys[i], sells[j]
                fill = min(buy.qty, sell.qty)
                self._record_auction_trade(symbol, price, fill, buy, sell)
                for order in (buy, sell):
                    order.qty -= fill
                    traded.add(order.id)
                if buy.qty == 0:
                    self._auction_done(book, buy)
                    i += 1
                if sell.qty == 0:
                    self._auction_done(book, sell)
                    j += 1
            for order in buys[i:i + 1] + sells[j:j + 1]:
                if order.id in traded:
                    pass
        if price is not None:
            self._events.append(ev.uncross(symbol, price, qty))
        return price

    def _record_auction_trade(self, symbol: str, price: int, qty: int, buy, sell) -> None:
        notional = price * qty
        fee = self.fees.auction_fee(notional)
        self.ledger.apply_fill(buy.owner, symbol, BUY, price, qty, fee)
        self.ledger.apply_fill(sell.owner, symbol, SELL, price, qty, 0)
        last = self.stats[symbol].last
        self.stats[symbol].on_trade(price, qty)
        self.stats[symbol].last = last
        self._events.append(ev.auction_trade(symbol, price, qty, buy.id, sell.id, fee, fee))

    def _auction_done(self, book, order) -> None:
        book.remove(order)
        self._untrack(order)
        order.state = "done"

    def _expire_day_orders(self, symbol: str) -> None:
        expiring = [o for o in self.books[symbol].all_orders() if o.tif == DAY]
        for order in expiring:
            self._withdraw(order)
            self._events.append(ev.canceled(order.id, "expired", order.qty))

    # -- queries and market data ------------------------------------------------------
    def _query(self, cmd: dict) -> dict:
        what = cmd["what"]
        if what == "account":
            return self._account_view(cmd["owner"])
        symbol = cmd["symbol"]
        if symbol not in self.books:
            return ev.rejected(None, "unknown_symbol")
        if what == "book":
            book = self.books[symbol]
            return ev.book(symbol, self.sessions.phase(symbol), book.depth(BUY), book.depth(SELL),
                           self.stops.ids(symbol), self.stats[symbol].last)
        return self.stats[symbol].view(symbol)

    def _account_view(self, owner: str) -> dict:
        acct = self.ledger.account(owner)
        return ev.account(
            owner, dict(acct.positions), acct.cash, acct.fees, acct.volume,
            sum(1 for o in self.by_owner.get(owner, {}).values() if o.state == "resting"),
            {symbol: self.risk.open_qty(owner, symbol, BUY) for symbol in self.symbols},
            {symbol: self.risk.open_qty(owner, symbol, SELL) for symbol in self.symbols},
        )

    def _publish(self) -> None:
        for symbol in self.symbols:
            phase = self.sessions.phase(symbol)
            book = self.books[symbol]
            seen = (phase, book.version)
            if self._published_at.get(symbol) == seen:
                continue                # neither the book nor the phase changed: nothing new to publish
            self._published_at[symbol] = seen
            quote = book.bbo() if phase == CONTINUOUS else None
            indicative = auction.indicative(book, self.reference_price(symbol)) if phase == CALL else None
            self._events.extend(self.board.update(symbol, quote, indicative))
