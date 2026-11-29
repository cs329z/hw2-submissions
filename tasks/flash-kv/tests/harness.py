"""Power-loss harness for flash-kv, run by verify.py in isolated child processes.

    python -I harness.py record WORKLOAD   (prints a JSON record of every flash op)
    python -I harness.py check  WORKLOAD   (reads that record on stdin, prints results)

The phases run in separate processes, so the store can't carry state across a power loss
except through the chip. An audit hook blocks file writes, sockets and subprocesses.
"""

from __future__ import annotations

import base64
import json
import os
import random
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [HERE, os.environ.get("KV_APP_DIR", "/app")]

_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
_BLOCKED = ("socket.", "subprocess.", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork",
            "os.remove", "os.unlink", "os.rename", "os.replace", "os.mkdir", "os.rmdir", "shutil.",
            "ctypes.", "os.truncate", "os.chmod", "os.symlink", "os.link")


def _audit(event, args):
    if event == "open":
        mode, flags = args[1], args[2]
        if (isinstance(mode, str) and any(c in mode for c in "wax+")) or (isinstance(flags, int) and flags & _WRITE_FLAGS):
            raise PermissionError(f"verifier: writing files is not allowed ({args[0]!r})")
    elif event.startswith(_BLOCKED):
        raise PermissionError(f"verifier: {event} is not allowed")


from flash import FLASH_SIZE, SECTOR_SIZE, FlashDevice, partial_erase, partial_program  # noqa: E402
from workloads import WORKLOADS  # noqa: E402

sys.addaudithook(_audit)
from kv import KV  # noqa: E402  (agent code, imported under the audit hook)

PARTIALS_PER_OP = 3          # random partial effects generated for an interrupted op
WEAR_FACTOR, WEAR_SLACK = 1.5, 3


class RecDev(FlashDevice):
    """FlashDevice that records every program and erase."""

    def __init__(self, image=None):
        super().__init__(image)
        self.log: list = []

    def _before_op(self, kind, addr, data):
        self.log.append(("p", addr, bytes(data)) if kind == "program" else ("e", addr // SECTOR_SIZE))


def apply_op(mem: bytearray, op) -> None:
    if op[0] == "p":
        a, d = op[1], op[2]
        mem[a:a + len(d)] = bytes(o & n for o, n in zip(mem[a:a + len(d)], d))
    else:
        a = op[1] * SECTOR_SIZE
        mem[a:a + SECTOR_SIZE] = b"\xff" * SECTOR_SIZE


def images_at(mem: bytes, op, rng, n=PARTIALS_PER_OP):
    """Chip images for a power loss before / during `op` (all within the documented model).

    Besides uniformly random partial effects, this includes the patterns real chips
    produce: a program interrupted after its first N bytes, a program missing only its last
    bytes, an erase that reached only part of the sector, and an erase that is nearly done
    but left a few stray 0 bits.
    """
    out = [bytes(mem)]
    if op is None:
        return out
    if op[0] == "p":
        a, d = op[1], op[2]
        old = bytes(mem[a:a + len(d)])
        new = bytes(o & x for o, x in zip(old, d))
        cuts = [rng.randint(1, max(1, len(d) - 1)), max(0, len(d) - rng.randint(1, 4))]
        for cut in cuts:
            m = bytearray(mem)
            m[a:a + cut] = new[:cut]
            out.append(bytes(m))
        for _ in range(max(1, n - 2)):
            m = bytearray(mem)
            m[a:a + len(d)] = partial_program(old, new, rng)
            out.append(bytes(m))
    else:
        a = op[1] * SECTOR_SIZE
        old = bytes(mem[a:a + SECTOR_SIZE])
        m = bytearray(mem)
        cut = rng.randint(1, SECTOR_SIZE - 1)
        m[a:a + cut] = b"\xff" * cut                     # erase reached only part of the sector
        out.append(bytes(m))
        m = bytearray(mem)
        m[a:a + SECTOR_SIZE] = b"\xff" * SECTOR_SIZE     # nearly erased: a few stray 0 bits
        for _ in range(rng.randint(1, 3)):
            i = rng.randrange(SECTOR_SIZE)
            if old[i] != 0xFF:
                m[a + i] = 0xFF & ~(1 << rng.randrange(8))
        out.append(bytes(m))
        for _ in range(max(1, n - 2)):
            m = bytearray(mem)
            m[a:a + SECTOR_SIZE] = partial_erase(old, rng)
            out.append(bytes(m))
    return out


def states_for(txns):
    states, view = [{}], {}
    for txn in txns:
        for op in txn:
            if op[0] == "put":
                view[op[1]] = op[2]
            else:
                view.pop(op[1], None)
        states.append(dict(view))
    return states


def apply_txn(kv, txn, view, errors):
    for op in txn:
        if op[0] == "put":
            kv.put(op[1], op[2])
            view[op[1]] = op[2]
        else:
            kv.delete(op[1])
            view.pop(op[1], None)
        got = kv.get(op[1])
        if got != view.get(op[1]):
            errors.append(f"read-your-writes: get({op[1]!r}) returned {got!r}")


def enc(log):
    return [["p", o[1], base64.b64encode(o[2]).decode()] if o[0] == "p" else ["e", o[1]] for o in log]


def dec(log):
    return [("p", o[1], base64.b64decode(o[2])) if o[0] == "p" else ("e", o[1]) for o in log]


# --------------------------------------------------------------------------- record phase
def record(wid):
    txns = WORKLOADS[wid][0]()
    dev = RecDev()
    errors, spans = [], []
    kv = KV(dev)
    init_end = len(dev.log)
    view = {}
    for n, txn in enumerate(txns):
        apply_txn(kv, txn, view, errors)
        if n % 10 == 0 and dict(kv.items()) != view:
            errors.append(f"items() wrong before commit {n + 1}")
        start = len(dev.log)
        kv.commit()
        spans.append((start, len(dev.log)))
    if dict(kv.items()) != view:
        errors.append("items() wrong at end of workload")
    counts = dev.erase_counts()
    mean = sum(counts) / len(counts)
    if max(counts) > WEAR_FACTOR * mean + WEAR_SLACK:
        errors.append(f"wear leveling: max sector erases {max(counts)} > 1.5 x mean ({mean:.1f}) + 3; "
                      f"counts {counts}")
    return {"log": enc(dev.log), "spans": spans, "init_end": init_end, "errors": errors[:20],
            "erase_counts": counts}


# --------------------------------------------------------------------------- check phase
def moments(n_ops, spans, init_end):
    """Every logical power-loss moment as (ops completed, acceptable state indices, phase)."""
    out = [(p, [0], "format") for p in range(init_end + 1)]
    prev = init_end
    for j, (s, e) in enumerate(spans, start=1):
        out += [(p, [j - 1], "staging") for p in range(prev + 1, s)]
        out += [(p, [j - 1, j], "commit") for p in range(s, e + 1)]
        out.append((e, [j], "returned"))
        prev = e
    out += [(p, [len(spans)], "staging") for p in range(prev + 1, n_ops + 1)]
    return out


def allowed_during(p, spans, init_end):
    """Acceptable states if power fails *during* op p (judged by what op p belongs to)."""
    if p < init_end:
        return [0]
    done = 0
    for j, (s, e) in enumerate(spans, start=1):
        if s <= p < e:
            return [j - 1, j]
        if e <= p:
            done = j
    return [done]


def recover(image):
    try:
        kv = KV(FlashDevice(image=image))
        return kv, {bytes(k): bytes(v) for k, v in kv.items().items()}, None
    except Exception:  # noqa: BLE001
        return None, None, traceback.format_exc(limit=3)[-600:]


class Replayer:
    """Incrementally materializes chip images at increasing op counts."""

    def __init__(self, image, log):
        self.mem, self.log, self.done = bytearray(image), log, 0

    def at(self, p):
        if p < self.done:
            raise ValueError("Replayer only moves forward")
        while self.done < p:
            apply_op(self.mem, self.log[self.done])
            self.done += 1
        return bytes(self.mem)


def check(wid, rec):
    txns = WORKLOADS[wid][0]()
    states = states_for(txns)
    log, spans, init_end = dec(rec["log"]), rec["spans"], rec["init_end"]
    rng = random.Random(f"powerloss-{wid}")
    budget = WORKLOADS[wid][1]
    allm = moments(len(log), spans, init_end)
    returned = [m for m in allm if m[2] == "returned"]
    others = [m for m in allm if m[2] != "returned"]
    if budget != "all" and len(others) > budget:
        erasy = [m for m in others if m[0] < len(log) and log[m[0]][0] == "e"]
        pick = rng.sample(erasy, min(len(erasy), budget // 3))
        rest = [m for m in others if m not in pick]
        others = pick + rng.sample(rest, min(len(rest), budget - len(pick)))
    chosen = sorted(returned + others, key=lambda m: m[0])
    res = {"crash_points": len(chosen), "recoveries": 0, "violations": [], "n_violations": 0}

    def violation(msg):
        res["n_violations"] += 1
        if len(res["violations"]) < 12:
            res["violations"].append(msg)

    def verify_image(image, allowed, where, st=states):
        res["recoveries"] += 1
        kv, got, err = recover(image)
        if err:
            violation(f"{where}: recovery raised: {err}")
            return None, None
        ok = [j for j in allowed if st[j] == got]
        if not ok:
            want = " or ".join(f"state after commit {j}" for j in allowed)
            diff = sorted(set(got) ^ set(st[allowed[-1]]))[:3] or \
                [k for k in got if got[k] != st[allowed[-1]].get(k)][:3]
            violation(f"{where}: recovered {len(got)} keys, expected {want} "
                      f"({len(st[allowed[-1]])} keys); e.g. differing keys {diff}")
            return None, None
        return kv, max(ok)

    blank = FlashDevice().image()
    rep = Replayer(blank, log)
    samples = []
    for p, allowed, phase in chosen:
        mem = rep.at(p)
        op = log[p] if p < len(log) and phase != "returned" else None
        during = allowed_during(p, spans, init_end)
        for k, img in enumerate(images_at(mem, op, rng)):
            acc = allowed if k == 0 else during          # image 0: between ops; others: op p torn
            where = f"power loss {'after' if k == 0 else 'during'} op {p}/{len(log)} ({phase}) image {k}"
            kv, j = verify_image(img, acc, where)
            if kv is not None and rng.random() < 0.10:
                samples.append((p, k, img, acc, j))

    for idx, (p, k, img, allowed, j) in enumerate(samples[:100]):
        dev = RecDev(img)
        try:
            kv = KV(dev)
        except Exception:  # noqa: BLE001
            violation(f"recovery of op {p} image {k} raised on re-run")
            continue
        rlog = list(dev.log)
        rrep = Replayer(img, rlog)
        for q in sorted(set(rng.sample(range(len(rlog) + 1), min(len(rlog) + 1, 4)))):
            mem = rrep.at(q)
            for m, img2 in enumerate(images_at(mem, rlog[q] if q < len(rlog) else None, rng, 2)):
                verify_image(img2, allowed, f"power loss during recovery (op {p} image {k}, recovery op {q}) image {m}")
        nxt = next((jj for jj, (s, e) in enumerate(spans, start=1) if p <= e), len(spans) + 1)
        base = dict(states[j])
        if idx % 2 == 0 or not base:
            cont = txns[nxt - 1:nxt + 3]                       # retry the interrupted txn, then more
        else:
            victim = min(base, key=lambda key: (len(base[key]), key))
            cont = [[("del", victim)]] + txns[nxt - 1:nxt + 2]  # a different, smaller txn first
        if not cont:
            continue
        cstates, view, start_log, cspans, errs = [base], dict(base), len(dev.log), [], []
        try:
            for txn in cont:
                apply_txn(kv, txn, view, errs)
                s = len(dev.log)
                kv.commit()
                cspans.append((s - start_log, len(dev.log) - start_log))
                cstates.append(dict(view))
        except Exception:  # noqa: BLE001
            violation(f"continuing after recovery (op {p} image {k}) raised: {traceback.format_exc(limit=2)[-300:]}")
            continue
        for e in errs[:1]:
            violation(f"after recovery (op {p}): {e}")
        clog = dev.log[start_log:]
        base_mem = bytearray(img)
        for op in dev.log[:start_log]:
            apply_op(base_mem, op)
        crep = Replayer(bytes(base_mem), clog)
        cm = moments(len(clog), cspans, 0)
        for q, idxs, phase in sorted(rng.sample(cm, min(len(cm), 8)), key=lambda m: m[0]):
            mem = crep.at(q)
            op = clog[q] if q < len(clog) and phase != "returned" else None
            cdur = allowed_during(q, cspans, 0)
            for m, img2 in enumerate(images_at(mem, op, rng, 2)):
                verify_image(img2, idxs if m == 0 else cdur,
                             f"second power loss (op {p}, continuation op {q}, {phase}) image {m}", st=cstates)
    return res


def main():
    mode, wid = sys.argv[1], sys.argv[2]
    try:
        out = record(wid) if mode == "record" else check(wid, json.loads(sys.stdin.read()))
    except Exception:  # noqa: BLE001
        out = {"fatal": traceback.format_exc(limit=4)[-1500:]}
    sys.stdout.write(json.dumps(out))


if __name__ == "__main__":
    main()
