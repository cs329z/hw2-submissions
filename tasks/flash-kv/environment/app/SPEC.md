# Power-loss-safe key-value store on raw NOR flash: specification

Implement class `KV` in `/app/kv.py`. It stores everything on the simulated flash chip in
`/app/flash.py` (16 sectors × 4 KiB). Read that file's docstring carefully: flash can only
clear bits, only whole sectors can be erased, sectors wear out, and power can fail in the
middle of a program or an erase.

## API

```python
from flash import FlashDevice
from kv import KV

kv = KV(dev)                  # open: format a blank (all-0xFF) chip, or recover an existing one
kv.put(b"key", b"value")      # stage a write in the current transaction
kv.delete(b"key")             # stage a delete (deleting a missing key is allowed)
kv.get(b"key")                # -> bytes or None; sees staged (uncommitted) changes too
kv.items()                    # -> dict[bytes, bytes] of the current view, staged changes included
kv.commit()                   # atomically and durably apply every change staged since the last commit
```

Everything staged between two `commit()` calls is one transaction. `commit()` with nothing
staged is allowed.

## Limits (the store must work for every workload within them)

- Keys are 1–32 bytes; values are 0–256 bytes (any byte values).
- The **footprint** of an entry is `len(key) + len(value) + 8`. The sum of footprints of
  all keys in the current view never exceeds **32,000 bytes** (half the chip).
- The footprint of one transaction, summed over every `put` (`len(key)+len(value)+8`) and
  `delete` (`len(key)+8`) staged in it, never exceeds **7,000 bytes**. That is larger than a
  4 KiB sector, so a transaction can't always fit in one sector.
- There is no limit on the number of transactions. Workloads write many times the chip's
  capacity, so sectors must be reclaimed (garbage-collected and erased).

## Guarantees (all are tested)

1. **Read-your-writes.** `get`/`items` reflect every staged and committed change made
   through this `KV` object.
2. **Durability and atomicity.** After a power loss at any moment, including in the
   middle of a program or erase, `KV(dev).items()` equals exactly the state produced by
   the last `commit()` that returned. If power failed *during* a `commit()` call, the state
   from just before that commit is also acceptable. Never anything else: no partial
   transaction, no older state, no resurrected or invented data.
3. **Power-loss-safe recovery.** Power loss *while* `KV(dev)` is formatting or recovering,
   followed by another `KV(dev)`, still satisfies guarantee 2.
4. **Repeated power loss.** After recovering, the store keeps working, and further
   commits and power losses keep satisfying guarantee 2 relative to the recovered state,
   any number of times.
5. **Capacity.** Within the limits above, the store never raises and never loses data, no
   matter how long the workload runs.
6. **Wear leveling.** Over any workload, the most-erased sector must not be erased more
   than `1.5 × (average erases per sector) + 3` times. Workloads include data that is
   written once and never changed alongside heavily updated data.

## Rules

- Use only the `FlashDevice` passed to `KV` for persistent state (no files, no globals that
  survive a power loss; the verifier creates a fresh Python object after every power loss).
- Standard library only. Don't modify `flash.py`; the verifier uses its own copy.
- Performance: a workload of a few thousand operations should run in a few seconds, and
  `KV(dev)` on a full chip should take well under a second.

## How it will be tested

Hidden workloads, including ones that sit at the footprint limit with heavy churn, ones
that delete heavily, and ones that mix cold and hot data, are run with every flash
operation recorded and erase counts checked. The verifier then simulates power loss
before, after, and *during* many (for short workloads, all) program and erase operations,
with random partial effects as documented. For each case it recovers and checks guarantee
2. It also cuts power during recovery, and again after continuing the workload on a
recovered store (including retrying the same transaction). Reward is 1 only if every check
passes.
