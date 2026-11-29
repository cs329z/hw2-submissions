"""Simulated NOR flash chip. This is the only storage your key-value store may use.
The verifier uses this exact file.

Geometry
    16 sectors × 4096 bytes = 64 KiB, byte-addressed 0..65535. Sector s covers
    addresses [s*4096, (s+1)*4096). A brand-new chip is fully erased (every byte 0xFF).

Operations (all synchronous: when a call returns, its effect is durable)
    read(addr, n)        -> bytes   n bytes starting at addr (may span sectors).
    program(addr, data)             Program bytes inside ONE sector. Flash can only
                                    clear bits: each stored byte becomes
                                    `old & new`. A bit that is 0 can only be set back to 1
                                    by erasing the whole sector. Programming the same bytes
                                    again is allowed (it can only clear more bits).
    erase(sector)                   Set every byte of the sector to 0xFF.

Wear
    Sectors wear out with erases. erase_counts() returns how many times each sector has
    been erased. See SPEC.md for the wear-leveling requirement.

Power-loss model
    Power can fail before or after any operation, or DURING a program or erase:
      * During program(addr, data): each bit the call was going to clear (1 -> 0) may or
        may not have been cleared, independently. Bits outside [addr, addr+len) are
        untouched.
      * During erase(sector): each bit of that sector that was 0 may or may not have been
        set back to 1, independently. So the sector can hold any mix of its old content
        and 0xFF bits, and it may even look partially valid.
    Reads never change the chip.

Testing helpers
    FlashDevice(fail_after=n, rng=...) raises PowerLoss during its n-th program/erase
    (counting from 0), after applying a random partial effect of that operation.
    image() returns the chip contents; FlashDevice(image=...) starts a chip from them, so
    `FlashDevice(image=dev.image())` is "power back on".
"""

from __future__ import annotations

import random
from typing import Optional

SECTOR_SIZE = 4096
NUM_SECTORS = 16
FLASH_SIZE = SECTOR_SIZE * NUM_SECTORS


class PowerLoss(Exception):
    """Raised by a FlashDevice created with fail_after when power fails."""


def partial_program(old: bytes, new: bytes, rng: random.Random) -> bytes:
    """Bytes after an interrupted program: each to-be-cleared bit independently done or not."""
    out = bytearray(old)
    for i, (o, n) in enumerate(zip(old, new)):
        clear = o & ~n & 0xFF
        out[i] = o & ~(clear & rng.getrandbits(8)) & 0xFF
    return bytes(out)


def partial_erase(old: bytes, rng: random.Random) -> bytes:
    """Bytes after an interrupted erase: each 0 bit independently set back to 1 or not."""
    return bytes((o | (~o & rng.getrandbits(8))) & 0xFF for o in old)


class FlashDevice:
    def __init__(self, image: Optional[bytes] = None, fail_after: Optional[int] = None,
                 rng: Optional[random.Random] = None):
        self.size = FLASH_SIZE
        self.sector_size = SECTOR_SIZE
        self.num_sectors = NUM_SECTORS
        self._mem = bytearray(image) if image is not None else bytearray(b"\xff" * FLASH_SIZE)
        if len(self._mem) != FLASH_SIZE:
            raise ValueError("bad image size")
        self._erases = [0] * NUM_SECTORS
        self._ops = 0
        self._fail_after = fail_after
        self._rng = rng or random.Random()

    # ------------------------------------------------------------------ API
    def read(self, addr: int, n: int) -> bytes:
        if not (isinstance(addr, int) and isinstance(n, int)) or n < 0 or addr < 0 or addr + n > FLASH_SIZE:
            raise IndexError(f"read({addr}, {n}) out of range")
        return bytes(self._mem[addr:addr + n])

    def program(self, addr: int, data: bytes) -> None:
        data = bytes(data)
        if not isinstance(addr, int) or addr < 0 or addr + len(data) > FLASH_SIZE:
            raise IndexError(f"program({addr}, {len(data)} bytes) out of range")
        if data and addr // SECTOR_SIZE != (addr + len(data) - 1) // SECTOR_SIZE:
            raise ValueError("program() must stay within one sector")
        old = bytes(self._mem[addr:addr + len(data)])
        new = bytes(o & d for o, d in zip(old, data))
        self._op("program", addr, data, old, new)

    def erase(self, sector: int) -> None:
        if not isinstance(sector, int) or not 0 <= sector < NUM_SECTORS:
            raise IndexError(f"erase({sector!r}) out of range")
        addr = sector * SECTOR_SIZE
        old = bytes(self._mem[addr:addr + SECTOR_SIZE])
        self._op("erase", addr, None, old, b"\xff" * SECTOR_SIZE)
        self._erases[sector] += 1

    def erase_counts(self) -> list[int]:
        return list(self._erases)

    def image(self) -> bytes:
        return bytes(self._mem)

    # ------------------------------------------------------------ internals
    def _op(self, kind, addr, data, old, new) -> None:
        self._before_op(kind, addr, data)
        if self._fail_after is not None and self._ops == self._fail_after:
            partial = partial_program(old, new, self._rng) if kind == "program" else partial_erase(old, self._rng)
            self._mem[addr:addr + len(partial)] = partial
            raise PowerLoss(f"power lost during {kind} #{self._ops}")
        self._mem[addr:addr + len(new)] = new
        self._ops += 1

    def _before_op(self, kind: str, addr: int, data) -> None:
        """Hook for test harnesses (the verifier records every operation here)."""
