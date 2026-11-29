"""Write the agent-visible data for the evolved-genome-reconstruction task.

Run from the repository root (pure standard library, fully deterministic):

    python3 tasks/evolved-genome-reconstruction/data_generation/generate_data.py

It writes into environment/data/:
  ancestor.fasta, ancestor.gff3          the ancestral chromosome and its annotation
  examples/line_01/, examples/line_02/   two solved evolved lines: reads, the true
                                         evolved chromosome, and a table of its changes

The hidden lines used for grading are NOT written here: the verifier generates
them at grading time from tests/linegen.py (same rules, different seeds).
This folder and tests/ are never copied into the agent's container.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "tests"))
import linegen  # noqa: E402

DATA = TASK / "environment" / "data"
EXAMPLE_SEEDS = {"line_01": 101, "line_02": 102}


def main() -> None:
    if DATA.exists():
        shutil.rmtree(DATA)
    anc = linegen.Ancestor()
    linegen.write_ancestor(anc, DATA)
    for name, seed in EXAMPLE_SEEDS.items():
        genome, changes = linegen.write_line(anc, seed, DATA / "examples" / name, with_truth=True)
        print(f"{name} (seed {seed}): {len(genome):,} bp, {len(changes)} changes")
        print("  " + linegen.describe(changes).replace("\n", "\n  ").rstrip())


if __name__ == "__main__":
    main()
