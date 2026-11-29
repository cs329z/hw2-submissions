"""Member accounts: positions, cash, fees and traded volume."""
from __future__ import annotations

from .model import BUY


class Account:
    def __init__(self, owner: str, symbols):
        self.owner = owner
        self.positions = {symbol: 0 for symbol in symbols}
        self.cash = 0
        self.fees = 0
        self.volume = 0             # cumulative traded notional, drives the fee tier


class Ledger:
    def __init__(self, symbols):
        self._symbols = list(symbols)
        self._accounts: dict[str, Account] = {}

    def account(self, owner: str) -> Account:
        acct = self._accounts.get(owner)
        if acct is None:
            acct = self._accounts[owner] = Account(owner, self._symbols)
        return acct

    def apply_fill(self, owner: str, symbol: str, side: str, price: int, qty: int, fee: int) -> None:
        acct = self.account(owner)
        notional = price * qty
        if side == BUY:
            acct.positions[symbol] += qty
            acct.cash -= notional
        else:
            acct.positions[symbol] -= qty
            acct.cash += notional
        if side != BUY:
            acct.cash -= fee
        acct.fees += max(fee, 0)

    def add_volume(self, owner: str, notional: int) -> None:
        self.account(owner).volume += notional

    def state(self) -> dict:
        return {
            owner: {"positions": dict(acct.positions), "cash": acct.cash, "fees": acct.fees, "volume": acct.volume}
            for owner, acct in self._accounts.items()
        }

    def load(self, state: dict) -> None:
        for owner, saved in state.items():
            acct = self.account(owner)
            acct.positions.update(saved["positions"])
            acct.cash, acct.volume = saved["cash"], saved["volume"]
