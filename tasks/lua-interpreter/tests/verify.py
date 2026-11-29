"""Verifier for lua-interpreter.

Runs the agent's /app/lua.py with `python3 -I -S` (standard library only) on
Lua scripts it has never seen (tests/hidden/*.lua), from inside the script's
directory, and compares standard output byte for byte with the output of the
reference interpreter, PUC-Rio Lua 5.4.9 (tests/hidden/*.out, produced by
tests/make_scripts.py). Reward is 1 only if every script matches.
"""

from __future__ import annotations

import difflib
import subprocess
import sys
from pathlib import Path

HIDDEN = Path(__file__).resolve().parent / "hidden"
PROGRAM = Path("/app/lua.py")
REWARD = Path("/logs/verifier/reward.txt")
TIMEOUT = 60


def main() -> int:
    REWARD.parent.mkdir(parents=True, exist_ok=True)
    scripts = sorted(HIDDEN.glob("*.lua"))
    passed = 0
    for script in scripts:
        expected = script.with_suffix(".out").read_bytes()
        try:
            proc = subprocess.run([sys.executable, "-I", "-S", str(PROGRAM), script.name], cwd=HIDDEN,
                                  capture_output=True, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            print(f"[FAIL] {script.stem}: timed out after {TIMEOUT}s")
            continue
        if proc.stdout == expected:
            passed += 1
            print(f"[PASS] {script.stem}")
            continue
        exp_lines = expected.decode("latin-1").splitlines()
        got_lines = proc.stdout.decode("latin-1").splitlines()
        diff = [l for l in difflib.unified_diff(exp_lines, got_lines, "expected", "got", lineterm="", n=0)][2:6]
        err = proc.stderr.decode("latin-1", errors="replace").strip().splitlines()
        tail = f" stderr: {err[-1][:200]}" if err else ""
        print(f"[FAIL] {script.stem}: " + " | ".join(d[:160] for d in diff) + tail)
    reward = 1 if scripts and passed == len(scripts) else 0
    print(f"\n{passed}/{len(scripts)} scripts produced exactly the reference output. reward={reward}")
    REWARD.write_text(f"{reward}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
