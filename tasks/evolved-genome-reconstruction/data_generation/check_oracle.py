"""Development check: run the reference tool on many random lines.

Shows that the reference tool reconstructs every line the generator can
produce, not only the hidden ones. Run inside the task image with the task
folder mounted at /task:

    docker run --rm -v "$PWD/tasks/evolved-genome-reconstruction:/task:ro" <image> \
        python3 /task/data_generation/check_oracle.py 1000 1100
"""

from __future__ import annotations

import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, "/task/tests")
sys.path.insert(0, "/task/solution")
import linegen  # noqa: E402
import reconstruct  # noqa: E402

ANC = linegen.Ancestor()


def check(seed: int) -> tuple[int, bool, list[str]]:
    work = Path(tempfile.mkdtemp(prefix=f"line_{seed}_"))
    linegen.write_ancestor(ANC, work)
    genome, changes = linegen.write_line(ANC, seed, work, with_truth=False)
    out = work / "out.fasta"
    try:
        reconstruct.reconstruct(str(work / "ancestor.fasta"), str(work / "ancestor.gff3"),
                                str(work / "reads_R1.fastq.gz"), str(work / "reads_R2.fastq.gz"),
                                str(out), verbose=False)
        _, got = reconstruct.load_fasta(str(out))
    except Exception as exc:  # noqa: BLE001
        return seed, False, [f"crash: {exc!r}"]
    if got == genome:
        return seed, True, []
    missed = [f"{s['label']} @{s['pos'] + 1}"
              for s in linegen.signatures(ANC, changes) if got.count(s["signature"]) != s["count"]]
    return seed, False, missed or ["extra change (all true changes present)"]


if __name__ == "__main__":
    lo, hi = int(sys.argv[1]), int(sys.argv[2])
    with Pool(4) as pool:
        results = pool.map(check, range(lo, hi))
    failed = [r for r in results if not r[1]]
    for seed, _, why in failed:
        print(f"seed {seed}: FAIL {why}")
    print(f"{len(results) - len(failed)} of {len(results)} lines reconstructed exactly")
