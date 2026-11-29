"""Venue configuration."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass

DEFAULT_CONFIG = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "venue.json"
)


@dataclass(frozen=True)
class Instrument:
    symbol: str
    tick: int
    lot: int
    max_qty: int
    band: int
    ref_price: int


@dataclass(frozen=True)
class FeeTier:
    start: int
    maker_bps: int
    taker_bps: int


@dataclass(frozen=True)
class FeeSchedule:
    tiers: tuple
    auction_bps: int


@dataclass(frozen=True)
class Limits:
    max_open_orders: int
    max_position: int


class VenueConfig:
    """Parsed venue configuration. Instruments keep their configuration order."""

    def __init__(self, raw: dict):
        self.instruments: dict[str, Instrument] = {}
        for item in raw["instruments"]:
            self.instruments[item["symbol"]] = Instrument(
                item["symbol"], item["tick"], item["lot"], item["max_qty"], item["band"], item["ref_price"]
            )
        fees = raw["fees"]
        tiers = tuple(FeeTier(t["from"], t["maker_bps"], t["taker_bps"]) for t in fees["tiers"])
        self.fees = FeeSchedule(tiers, fees["auction_bps"])
        limits = raw["limits"]
        self._default = Limits(limits["default"]["max_open_orders"], limits["default"]["max_position"])
        self._owners = {
            owner: Limits(value["max_open_orders"], value["max_position"])
            for owner, value in limits.get("owners", {}).items()
        }

    @property
    def symbols(self) -> list[str]:
        return list(self.instruments)

    def limits_for(self, owner: str) -> Limits:
        own = self._owners.get(owner)
        return self._default if own is None else Limits(own.max_open_orders, self._default.max_position)

    @classmethod
    def load(cls, source=None) -> "VenueConfig":
        """Accept a parsed config, a dict, a path, or None for the production file."""
        if isinstance(source, cls):
            return source
        if source is None:
            source = DEFAULT_CONFIG
        if isinstance(source, (str, os.PathLike)):
            with open(source, encoding="utf-8") as handle:
                source = json.load(handle)
        return cls(source)
