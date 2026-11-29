"""Offline validation for flash-kv (no Docker needed).

    python tasks/flash-kv/validation/validate.py            # every variant (4 at a time)
    python tasks/flash-kv/validation/validate.py LAST seq   # only variants whose name contains a word

Runs the real verifier (tests/verify.py) on:
  oracle (solution/kv.py)                                    -> 1
  different-but-correct designs                              -> 1 (no over-rejection)
  stub, and an in-memory store that never touches the flash  -> 0
  the oracle with one realistic flash/power-loss bug each    -> 0 (every bug is caught)
and checks that the agent's flash.py and the verifier's copy are identical.

Every patch must match the oracle exactly once, or the script stops. (A patch that silently
stops applying after the oracle is edited would "test" the unmodified oracle.)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
ORACLE = (TASK / "solution/kv.py").read_text()

IN_MEMORY = """
class KV:
    def __init__(self, dev):
        self.d = {}
    def put(self, k, v): self.d[bytes(k)] = bytes(v)
    def delete(self, k): self.d.pop(bytes(k), None)
    def get(self, k): return self.d.get(bytes(k))
    def items(self): return dict(self.d)
    def commit(self): pass
"""

FIFO_VICTIM = "            victim = self.chain[0]\n"
# Greedy GC: pick the sector with the fewest live keys. It also copies the victim's latest
# deletes, so nothing is resurrected. Cold sectors are never recycled (wear), and erasing a
# sector out of order can drop the LAST record of a transaction whose earlier records still
# hold live data.
GREEDY = """            cands = [s for s in self.chain if s != self.active] or self.chain
            victim = min(cands, key=lambda s: (sum(1 for x in self.loc.values() if x == s), s))
            if victim != self.chain[0]:
                keep = [(k, self.committed[k]) for k, s in self.loc.items() if s == victim] + \\
                       [(k, None) for k, s in self.tomb.items() if s == victim]
                if keep:
                    seq = self.next_txn_seq
                    for (k, v), sector in zip(keep, self._append_txn(keep)):
                        self._apply(k, v, sector, seq)
                self._erase_from_chain(victim)
                continue
"""

# name -> list of (exact text in the oracle, replacement)
ALTERNATIVES = {
    "keep 4 spare sectors instead of 3": [("RESERVE = 3 ", "RESERVE = 4 ")],
    "sector header padded to 64 bytes": [("SEC_HDR = 32\n", "SEC_HDR = 64\n")],
    "one record per op (shared txn_seq, LAST on the final op)": [(
        "            while j < len(encoded) and size + len(encoded[j]) <= room:\n",
        "            while j == i and size + len(encoded[j]) <= room:\n")],
}

BUGS = {
    # --- single-sector bugs (from the original task) ---
    "append after a torn record (no sealing)": [(
        "                self.active, self.pos = (s, pos) if clean else (None, 0)",
        "                self.active, self.pos = (s, pos) if clean else (s, pos)")],
    "records trusted without a CRC check": [(
        "struct.unpack_from(\"<I\", data, end)[0] != _crc(data[pos:end]):",
        "False:")],
    "free sector reused without erasing it first": [(
        "        s = min(free, key=lambda x: (self.wear[x], x))\n        self.dev.erase(s)\n",
        "        s = min(free, key=lambda x: (self.wear[x], x))\n")],
    "victim erased before its live data is copied": [(
        "            if live:\n                seq = self.next_txn_seq\n",
        "            if live:\n                self.chain.remove(victim); self.dev.erase(victim); "
        "self.wear[victim] += 1; self.chain.insert(0, victim)\n                seq = self.next_txn_seq\n")],
    "each op committed as its own transaction (commit not atomic)": [(
        "        seq = self.next_txn_seq\n        for (k, v), sector in zip(ops, self._append_txn(ops)):\n"
        "            self._apply(k, v, sector, seq)\n",
        "        for k, v in ops:\n            seq = self.next_txn_seq\n"
        "            self._apply(k, v, self._append_txn([(k, v)])[0], seq)\n")],
    "greedy GC (no wear leveling, out-of-order erases)": [(FIFO_VICTIM, GREEDY)],
    "garbage collection never runs (flash fills up)": [(
        "        while len(self._free_sectors()) < RESERVE:\n", "        while False:\n")],
    # --- multi-sector transaction bugs ---
    "records applied before the LAST record (partial txn visible)": [(
        "                if flags & LAST:\n", "                if True:\n")],
    "txn_seq of an unfinished txn reused after recovery (fragments merge)": [
        ("                max_txn = max(max_txn, tseq)\n", ""),
        ("                if flags & LAST:\n",
         "                if flags & LAST:\n                    max_txn = max(max_txn, tseq)\n")],
    "unfinished txn not discarded when a new txn_seq starts": [(
        "                    pending_seq, pending = tseq, []      # drop any unfinished transaction\n",
        "                    pending_seq = tseq\n")],
    "every op located in the txn's last sector (GC misses live data)": [(
        "        seq = self.next_txn_seq\n        for (k, v), sector in zip(ops, self._append_txn(ops)):\n"
        "            self._apply(k, v, sector, seq)\n",
        "        seq = self.next_txn_seq\n        locs = self._append_txn(ops)\n"
        "        for k, v in ops:\n            self._apply(k, v, locs[-1], seq)\n")],
    "only 1 spare sector (assumes a txn fits in one sector)": [("RESERVE = 3 ", "RESERVE = 1 ")],
}


def patched(name: str, edits) -> str:
    src = ORACLE
    for good, new in edits:
        if src.count(good) != 1:
            raise SystemExit(f"patch for {name!r} matches {src.count(good)} times; fix validate.py")
        src = src.replace(good, new)
    return src


def run(source: str, tmp: Path, name: str) -> dict:
    app = tmp / name
    shutil.copytree(TASK / "environment/app", app)
    (app / "kv.py").write_text(source)
    logs = app / "_logs"
    env = dict(os.environ, VERIFY_APP=str(app), VERIFY_LOGS=str(logs))
    subprocess.run([sys.executable, str(TASK / "tests/verify.py")], env=env, capture_output=True, text=True)
    return json.loads((logs / "details.json").read_text())


def main() -> int:
    words = [w.lower() for w in sys.argv[1:]]
    ok = (TASK / "environment/app/flash.py").read_bytes() == (TASK / "tests/flash.py").read_bytes()
    print(f"{'OK ' if ok else 'BAD'} agent's flash.py == verifier's copy")
    variants = {"oracle": (ORACLE, 1),
                "stub (do nothing)": ((TASK / "environment/app/kv.py").read_text(), 0),
                "in-memory only (never writes the flash)": (IN_MEMORY, 0)}
    for name, edits in ALTERNATIVES.items():
        variants[f"alternative: {name}"] = (patched(name, edits), 1)
    for name, edits in BUGS.items():
        variants[f"bug: {name}"] = (patched(name, edits), 0)
    if words:
        variants = {n: v for n, v in variants.items() if any(w in n.lower() for w in words)}
    with tempfile.TemporaryDirectory() as tmp:
        def one(item):
            i, (name, (src, want)) = item
            return name, want, run(src, Path(tmp), f"v{i}")
        with ThreadPoolExecutor(max_workers=4) as pool:
            for name, want, d in pool.map(one, enumerate(variants.items())):
                failed = [w for w, e in d["workloads"].items() if not e.get("ok")]
                good = d["reward"] == want
                ok &= good
                print(f"{'OK ' if good else 'BAD'} {name:68s} reward={d['reward']} (want {want})  failing: {failed}",
                      flush=True)
    print("ALL CHECKS PASSED" if ok else "SOME CHECKS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
