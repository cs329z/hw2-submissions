"""Fee schedule."""
from __future__ import annotations

from .config import FeeSchedule, FeeTier

AUCTION_BPS = 12        # flat rate charged to both sides of an auction trade


def round_half_up(numer: int, denom: int) -> int:
    """numer / denom rounded to the nearest integer. Non-negative operands."""
    return round(numer / denom)


def bps_amount(notional: int, bps: int) -> int:
    """notional * bps / 10000 in cents; a negative rate (rebate) rounds the same way in magnitude."""
    if bps >= 0:
        return round_half_up(notional * bps, 10000)
    return -((notional * -bps) // 10000)


class FeeEngine:
    def __init__(self, schedule: FeeSchedule):
        self.schedule = schedule

    def tier_for(self, volume: int) -> FeeTier:
        chosen = self.schedule.tiers[0]
        for tier in self.schedule.tiers:
            if tier.start <= volume:
                chosen = tier
                break
        return chosen

    def maker_fee(self, volume: int, notional: int) -> int:
        return bps_amount(notional, self.tier_for(volume).maker_bps)

    def taker_fee(self, volume: int, notional: int) -> int:
        return bps_amount(notional, self.tier_for(volume).taker_bps)

    def auction_fee(self, notional: int) -> int:
        return bps_amount(notional, AUCTION_BPS)
