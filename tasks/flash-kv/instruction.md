# Build a power-loss-safe key-value store on raw NOR flash

Implement a transactional key-value store, class `KV` in `/app/kv.py`, that keeps all of its
data on the simulated NOR flash chip in `/app/flash.py` (16 sectors × 4 KiB). Flash can
only clear bits (1 → 0); only a whole sector can be erased back to 0xFF; sectors wear out;
and power can fail before, after, or in the middle of any program or erase, leaving
partially programmed bytes or a half-erased sector. The exact model is in the docstring
of `/app/flash.py`, and `FlashDevice(fail_after=n)` lets you simulate it.

`/app/SPEC.md` defines the API, the limits your store must support (a single transaction
can be larger than a sector), and the guarantees it must keep. In short: after power loss at *any* moment (including during commit, garbage
collection, and recovery itself), reopening the store must yield exactly the state of the
last completed `commit()`, with no partial transactions and no lost or resurrected data.
That has to hold for workloads that write far more than the chip's capacity, and erases
must be spread evenly across sectors (wear leveling).

Your store will be tested on hidden workloads by cutting power at many points and checking
every recovered state and the sector erase counts. Use only the standard library, don't
modify `flash.py`, and keep all persistent state on the chip.
