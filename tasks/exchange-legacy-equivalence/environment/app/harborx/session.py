"""Trading phases."""
from __future__ import annotations

CLOSED, CALL, CONTINUOUS, HALTED = "closed", "call", "continuous", "halted"

ALLOWED = {
    (CLOSED, CALL),
    (CALL, CONTINUOUS),
    (CALL, HALTED),
    (CALL, CLOSED),
    (CONTINUOUS, CALL),
    (CONTINUOUS, HALTED),
    (CONTINUOUS, CLOSED),
    (HALTED, CALL),
    (HALTED, CONTINUOUS),
    (HALTED, CLOSED),
}


def entry_gate(phase: str):
    """Reject reason for order entry and amendment in `phase`, or None."""
    if phase == CLOSED:
        return "market_closed"
    if phase == HALTED:
        return "halted"
    return None


class Sessions:
    def __init__(self, symbols):
        self._phase = {symbol: CLOSED for symbol in symbols}

    def phase(self, symbol: str) -> str:
        return self._phase[symbol]

    def allowed(self, current: str, target: str) -> bool:
        return (current, target) in ALLOWED

    def set(self, symbol: str, phase: str) -> None:
        self._phase[symbol] = phase
