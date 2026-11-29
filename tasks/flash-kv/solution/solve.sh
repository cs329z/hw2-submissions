#!/bin/bash
# Oracle: a log-structured flash store (CRC'd records; a transaction may span several records
# and sectors and only counts once its LAST record is valid; sealed sectors on torn writes;
# FIFO copy-forward garbage collection for wear leveling). See solution/kv.py.
set -euo pipefail
cp /solution/kv.py /app/kv.py
cd /app && python3 - <<'PY'
import random
from flash import FlashDevice, PowerLoss
from kv import KV
rng = random.Random(0)
dev = FlashDevice(rng=rng)
kv = KV(dev)
for i in range(300):
    kv.put(b"k%d" % (i % 50), b"v" * (i % 200))
    if i % 41 == 0:
        dev._fail_after = dev._ops + 1
        try:
            kv.commit()
        except PowerLoss:
            pass
        dev = FlashDevice(image=dev.image(), rng=rng)
        kv = KV(dev)
    else:
        kv.commit()
for i in range(30):                       # transactions larger than one 4 KiB sector
    want = dict(kv.items())
    for j in range(24):
        kv.put(b"big%02d" % j, bytes([i]) * 250)
        want[b"big%02d" % j] = bytes([i]) * 250
    dev._fail_after = dev._ops + 3 if i % 3 == 0 else None
    try:
        kv.commit()
    except PowerLoss:
        pass
    dev = FlashDevice(image=dev.image(), rng=rng)
    kv = KV(dev)
    assert kv.items() == want or i % 3 == 0, i
print("smoke test ok:", len(kv.items()), "keys")
PY
