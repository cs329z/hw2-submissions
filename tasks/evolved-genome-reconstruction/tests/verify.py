"""Run the agent's reconstruction tool on hidden evolved lines and check the results.

The hidden lines are generated here, at grading time, by linegen.py: the same
ancestor and the same rules as the two example lines the agent was given, but
different random seeds. For each line the tool is run as

    python3 /app/tool/reconstruct.py --ancestor A.fasta --annotation A.gff3 \
        --r1 R1.fastq.gz --r2 R2.fastq.gz --out evolved.fasta

and its output must be a single FASTA record whose sequence exactly equals the
line's true chromosome (letter case and line breaks are ignored).

Exit code 0 (reward 1) only if every hidden line is reconstructed exactly.
Per-line and per-change diagnostics are printed and saved to
/logs/verifier/details.json as evidence of partial progress.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import linegen  # noqa: E402

TOOL = Path("/app/tool/reconstruct.py")
HIDDEN = Path("/tmp/hidden_lines")
DETAILS = Path("/logs/verifier/details.json")
HIDDEN_SEEDS = list(range(201, 217))
TIME_LIMIT_SEC = 300  # per line; the reference tool needs a few seconds


def read_fasta(path: Path) -> tuple[int, str]:
    """Return (number of records, concatenated sequence in upper case)."""
    records, chunks = 0, []
    for line in path.read_text(errors="replace").splitlines():
        if line.startswith(">"):
            records += 1
        else:
            chunks.append("".join(line.split()))
    return records, "".join(chunks).upper()


def check_line(anc: linegen.Ancestor, number: int, seed: int) -> dict:
    folder = HIDDEN / f"line_{number:02d}"
    truth, changes = linegen.write_line(anc, seed, folder, with_truth=False)
    out = folder / "evolved.fasta"
    result: dict = {"line": number, "exact_match": False, "changes": len(changes)}
    print(f"== hidden line {number} ({len(changes)} changes)")

    cmd = ["python3", str(TOOL),
           "--ancestor", str(HIDDEN / "ancestor.fasta"), "--annotation", str(HIDDEN / "ancestor.gff3"),
           "--r1", str(folder / "reads_R1.fastq.gz"), "--r2", str(folder / "reads_R2.fastq.gz"),
           "--out", str(out)]
    started = time.time()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=TIME_LIMIT_SEC, cwd=folder)
        result["exit_code"] = proc.returncode
        tail = (proc.stderr or "").strip().splitlines()[-3:]
    except subprocess.TimeoutExpired:
        result["message"] = f"Tool did not finish within {TIME_LIMIT_SEC} seconds."
        print("  " + result["message"])
        return result
    result["seconds"] = round(time.time() - started, 1)

    if not out.is_file():
        result["message"] = f"Tool wrote no output file (exit code {proc.returncode})."
        print("  " + result["message"])
        for line in tail:
            print("    stderr: " + line[:200])
        return result
    records, seq = read_fasta(out)
    if records != 1:
        result["message"] = f"Expected exactly 1 FASTA record, found {records}."
        print("  " + result["message"])
        return result

    rows = []
    for sig in linegen.signatures(anc, changes):
        ok = seq.count(sig["signature"]) == sig["count"]
        rows.append({"change": sig["label"], "ancestor_pos": sig["pos"] + 1, "captured": ok})
        print(f"  [{'x' if ok else ' '}] {sig['label']:<58} ancestor position {sig['pos'] + 1:>7,}")
    result["per_change"] = rows
    result["changes_captured"] = sum(r["captured"] for r in rows)
    result["exact_match"] = seq == truth
    result["message"] = (
        "Exact match." if result["exact_match"]
        else f"Differs from the true chromosome ({result['changes_captured']} of {len(rows)} "
             f"changes captured; submitted {len(seq):,} bp, true {len(truth):,} bp)."
    )
    print(f"  {result['message']} [{result['seconds']} s]")
    return result


def main() -> int:
    DETAILS.parent.mkdir(parents=True, exist_ok=True)
    details: dict = {"passed": False, "lines_total": len(HIDDEN_SEEDS), "lines_exact": 0}
    if not TOOL.is_file():
        details["message"] = f"{TOOL} does not exist."
        print(details["message"])
    else:
        anc = linegen.Ancestor()
        linegen.write_ancestor(anc, HIDDEN)
        lines = [check_line(anc, n, seed) for n, seed in enumerate(HIDDEN_SEEDS, start=1)]
        details["lines"] = lines
        details["lines_exact"] = sum(r["exact_match"] for r in lines)
        details["passed"] = details["lines_exact"] == len(lines)
        print(f"Hidden lines reconstructed exactly: {details['lines_exact']} of {len(lines)}")
    DETAILS.write_text(json.dumps(details, indent=2) + "\n")
    print("RESULT:", "PASS" if details["passed"] else "FAIL")
    return 0 if details["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
