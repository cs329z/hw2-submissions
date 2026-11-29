"""Deterministic hidden workloads (flash-kv). Each is a list of transactions; a transaction is a list of
("put", key, value) / ("del", key) ops. All workloads respect the limits in SPEC.md."""

from __future__ import annotations

import random

LIVE_LIMIT = 32_000
TXN_LIMIT = 7_000


def scaled(n: int) -> int:
    """Key-set sizes are tuned for a 24,000-byte live limit; scale them with LIVE_LIMIT."""
    return round(n * LIVE_LIMIT / 24_000)


def footprint(view: dict) -> int:
    return sum(len(k) + len(v) + 8 for k, v in view.items())


def op_cost(op) -> int:
    return len(op[1]) + (len(op[2]) if op[0] == "put" else 0) + 8


class Builder:
    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.view: dict[bytes, bytes] = {}
        self.txns: list[list] = []

    def value(self, lo: int, hi: int) -> bytes:
        return bytes(self.rng.randrange(256) for _ in range(self.rng.randint(lo, hi)))

    def txn(self, ops) -> None:
        """Append ops (dropping any that would break a limit) as one transaction."""
        view, cost, kept = dict(self.view), 0, []
        for op in ops:
            trial = dict(view)
            if op[0] == "put":
                trial[op[1]] = op[2]
            else:
                trial.pop(op[1], None)
            if footprint(trial) <= LIVE_LIMIT and cost + op_cost(op) <= TXN_LIMIT:
                view, cost = trial, cost + op_cost(op)
                kept.append(op)
        self.view = view
        self.txns.append(kept)


def w_small() -> list:
    b = Builder(1)
    keys = [f"k{i}".encode() for i in range(10)]
    for n in range(30):
        if n % 11 == 5:
            b.txn([])  # empty commit
            continue
        ops = []
        for _ in range(b.rng.randint(1, 4)):
            k = b.rng.choice(keys)
            ops.append(("del", k) if b.rng.random() < 0.25 else ("put", k, b.value(0, 60)))
        b.txn(ops)
    return b.txns


def w_churn_full() -> list:
    """Fill to just under the footprint limit, then overwrite/delete/re-add heavily."""
    b = Builder(2)
    keys = [f"user:{i:04d}".encode() for i in range(scaled(110))]
    i = 0
    while footprint(b.view) < LIVE_LIMIT - 600 and i < len(keys):
        b.txn([("put", keys[j], b.value(200, 240)) for j in range(i, min(i + 6, len(keys)))])
        i += 6
    for _ in range(380):
        ops = []
        for _ in range(b.rng.randint(1, 6)):
            k = b.rng.choice(keys)
            r = b.rng.random()
            if r < 0.2 and k in b.view:
                ops.append(("del", k))
            else:
                old = len(b.view.get(k, b""))
                ops.append(("put", k, b.value(max(0, old - 20), min(256, old + 20) if old else 230)))
        b.txn(ops)
    return b.txns


def w_big_txns() -> list:
    """Transactions of 8, 14 or 24 puts (up to ~6,900 bytes) over a key set near the live limit."""
    b = Builder(3)
    keys = [f"blob/{i:03d}".encode() for i in range(scaled(90))]
    for _ in range(140):
        b.txn([("put", b.rng.choice(keys), b.value(230, 256)) for _ in range(b.rng.choice([8, 14, 24]))])
    return b.txns


def w_tiny() -> list:
    """Hundreds of one-op transactions (many small log entries to compact)."""
    b = Builder(4)
    keys = [f"c{i}".encode() for i in range(300)]
    for _ in range(650):
        k = b.rng.choice(keys)
        b.txn([("del", k)] if b.rng.random() < 0.1 else [("put", k, b.value(0, 24))])
    return b.txns


def w_edge() -> list:
    """Binary keys/values, empty values, max sizes, deletes of missing keys, repeated keys."""
    b = Builder(5)
    keys = [b"\x00", b"\xff" * 32, b"a", b"a\x00b", bytes(range(1, 33)), b"dup", b"x" * 31]
    for n in range(160):
        ops = []
        for _ in range(b.rng.randint(1, 7)):
            k = b.rng.choice(keys)
            r = b.rng.random()
            if r < 0.15:
                ops.append(("del", b"missing-" + str(n).encode()))
            elif r < 0.35:
                ops.append(("del", k))
            elif r < 0.5:
                ops.append(("put", k, b""))
            elif r < 0.6:
                ops.append(("put", k, b"\x00" * 256))
            else:
                ops.append(("put", k, b.value(0, 256)))
        if n % 7 == 0:
            ops += [("put", b"dup", b"1"), ("put", b"dup", b"22"), ("del", b"dup"), ("put", b"dup", b"333")]
        b.txn(ops)
    return b.txns


def w_huge_txns() -> list:
    """Transactions of 5,000-7,000 bytes (they span sectors), mixing puts and deletes."""
    b = Builder(7)
    keys = [f"cfg/{i:03d}".encode() for i in range(scaled(110))]
    for n in range(70):
        ops = []
        for k in b.rng.sample(keys, b.rng.randint(22, 27)):
            ops.append(("del", k) if b.rng.random() < 0.12 else ("put", k, b.value(180, 256)))
        b.txn(ops)
    return b.txns


def w_tombstones() -> list:
    """Delete-heavy churn at the live limit. Cold keys written early are deleted much later
    (their deletes land in new sectors while the old puts are still on flash), some are
    re-added and deleted again, and every so often a whole prefix is deleted in one
    transaction and rebuilt. Garbage collection must never let an old put outlive its delete."""
    b = Builder(8)
    cold = [f"t/{i:04d}".encode() for i in range(scaled(105))]
    hot = [f"h/{i}".encode() for i in range(10)]
    for i in range(0, len(cold), 6):
        b.txn([("put", k, b.value(200, 236)) for k in cold[i:i + 6]])
    for n in range(520):
        ops = []
        for _ in range(b.rng.randint(1, 3)):                 # hot churn, including deletes
            k = b.rng.choice(hot)
            ops.append(("del", k) if b.rng.random() < 0.3 else ("put", k, b.value(20, 120)))
        present = [k for k in cold if k in b.view]
        absent = [k for k in cold if k not in b.view]
        if present and b.rng.random() < 0.35:              # delete old cold keys
            ops += [("del", k) for k in b.rng.sample(present, min(len(present), b.rng.randint(1, 3)))]
        if absent and b.rng.random() < 0.2:                # re-add some deleted ones
            ops += [("put", k, b.value(200, 236)) for k in b.rng.sample(absent, min(len(absent), 2))]
        if b.rng.random() < 0.08:                          # delete and re-put in one transaction
            k = b.rng.choice(cold)
            ops += [("del", k), ("put", k, b.value(0, 40)), ("del", k)]
        b.txn(ops)
        if n % 130 == 129:                                 # delete a whole prefix, then rebuild it
            b.txn([("del", k) for k in cold if k.startswith(b"t/00")])
            for i in range(0, 100, 6):
                b.txn([("put", k, b.value(200, 236)) for k in cold[i:i + 6] if k.startswith(b"t/00")])
    return b.txns


def w_cold_hot() -> list:
    """Mostly cold data written once, plus a small hot set updated constantly (wear leveling)."""
    b = Builder(6)
    cold = [f"archive/{i:03d}".encode() for i in range(scaled(88))]
    for i in range(0, len(cold), 7):
        b.txn([("put", k, b.value(200, 220)) for k in cold[i:i + 7]])
    hot = [f"counter/{i}".encode() for i in range(12)]
    for _ in range(2600):
        b.txn([("put", b.rng.choice(hot), b.value(40, 160)) for _ in range(b.rng.randint(1, 3))])
    return b.txns


WORKLOADS = {
    "small": (w_small, "all"),
    "churn_full": (w_churn_full, 450),
    "big_txns": (w_big_txns, 350),
    "tiny": (w_tiny, 350),
    "edge": (w_edge, 300),
    "cold_hot": (w_cold_hot, 400),
    "huge_txns": (w_huge_txns, 450),
    "tombstones": (w_tombstones, 450),
}
