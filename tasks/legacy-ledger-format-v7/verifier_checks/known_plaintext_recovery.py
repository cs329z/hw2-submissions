"""Solvability evidence: recover the record-region keystream from the samples alone.

Uses only what the agent sees: the sample .dat bytes and the memo text in the
sample CSVs. For each CSV memo it slides the memo's UTF-8 bytes across the file
and XORs them with the bytes underneath. At the memo's real position the result
is a run of keystream bytes whose consecutive differences are all the same, so
the scheme `ks[j] = start + step*j` shows up directly. Extrapolating that run back
to the first byte after the 20-byte header gives the key, which the script then
looks for among the header bytes.

Usage (from the task root): python3 verifier_checks/known_plaintext_recovery.py
"""

import csv
from collections import Counter
from pathlib import Path

SAMPLES = Path(__file__).resolve().parent.parent / "environment" / "samples"
MIN_LEN = 8   # memo bytes needed for a run that cannot plausibly occur by chance


def recover(dat_path):
    data = dat_path.read_bytes()
    with open(dat_path.with_suffix(".csv"), encoding="utf-8", newline="") as fh:
        memos = {r["memo"].encode() for r in csv.DictReader(fh)
                 if r["kind"] == "ENTRY" and len(r["memo"].encode()) >= MIN_LEN}
    hits = []
    for p in memos:
        p = p[:MIN_LEN]
        for off in range(20, len(data) - len(p)):
            ks = [data[off + t] ^ p[t] for t in range(len(p))]
            diffs = {(b - a) % 256 for a, b in zip(ks, ks[1:])}
            if len(diffs) == 1:
                step = diffs.pop()
                key = (ks[0] - step * (off - 20)) % 256   # keystream value at offset 20
                hits.append((step, key))
    return data, Counter(hits)


def main():
    steps = Counter()
    for dat in sorted(SAMPLES.glob("*.dat")):
        data, hits = recover(dat)
        (step, key), n = hits.most_common(1)[0]
        steps[step] += 1
        where = [i for i in range(20) if data[i] == key]
        print(f"{dat.name}: {n} memo hits agree on step={step}, key at offset 20 = {key}; "
              f"header byte(s) with that value: {where}")
    print("step across samples:", dict(steps))


if __name__ == "__main__":
    main()
