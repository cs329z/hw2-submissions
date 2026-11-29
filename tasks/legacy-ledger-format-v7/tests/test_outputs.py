"""Verifier: run /app/parse_ledger.py on every hidden LedgerPro 3 file.

Each hidden .dat is copied to a fresh temporary folder and parsed in its own
subprocess (20 s limit). A file passes only if the returned rows equal the
legacy export exactly (same rows, same order, same 8 keys, same strings).
Exits 0 only if every file passes. Per-file results, including the first
differing row, go to /logs/verifier/scenario_results.json.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

APP_DIR = Path(os.environ.get("APP_DIR", "/app"))
TESTS_DIR = Path(os.environ.get("TESTS_DIR", "/tests"))
LOG_DIR = Path(os.environ.get("LOG_DIR", "/logs/verifier"))
TIMEOUT_SEC = 20
COLUMNS = ["entry_id", "date", "kind", "account", "counterparty", "currency", "amount", "memo"]

RUNNER = r"""
import importlib.util, json, sys
sys.path.insert(0, sys.argv[3])
spec = importlib.util.spec_from_file_location("parse_ledger_mod", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
rows = mod.parse(sys.argv[2])
clean = [{str(k): str(v) for k, v in dict(r).items()} for r in rows]
print("__RESULT__" + json.dumps(clean, ensure_ascii=True))
"""


def run_case(module_path, case_id):
    with tempfile.TemporaryDirectory() as tmp:
        dat = Path(tmp) / "export.dat"
        shutil.copyfile(TESTS_DIR / "hidden" / f"{case_id}.dat", dat)
        try:
            proc = subprocess.run(
                [sys.executable, "-c", RUNNER, str(module_path), str(dat), str(APP_DIR)],
                capture_output=True, text=True, timeout=TIMEOUT_SEC, cwd=str(APP_DIR),
            )
        except subprocess.TimeoutExpired:
            return None, f"timed out after {TIMEOUT_SEC}s"
    marker = [ln for ln in proc.stdout.splitlines() if ln.startswith("__RESULT__")]
    if proc.returncode != 0 or not marker:
        err = (proc.stderr.strip().splitlines() or ["no output"])[-1]
        return None, f"error: {err[:300]}"
    return json.loads(marker[-1][len("__RESULT__"):]), None


def compare(want, got):
    if len(got) != len(want):
        return f"expected {len(want)} rows, got {len(got)}"
    for i, (w, g) in enumerate(zip(want, got)):
        if set(g) != set(COLUMNS):
            return f"row {i}: keys {sorted(g)}"
        for c in COLUMNS:
            if g[c] != w[c]:
                return f"row {i} (entry {w['entry_id']}): {c} expected {w[c]!r}, got {g[c]!r}"
    return None


def main():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    expected = json.loads((TESTS_DIR / "expected.json").read_text(encoding="utf-8"))
    module_path = APP_DIR / "parse_ledger.py"
    results = []
    if not module_path.is_file():
        print(f"FAIL: {module_path} does not exist")
        results = [{"id": c, "passed": False, "detail": "parse_ledger.py missing"} for c in expected]
    else:
        for case_id, want in expected.items():
            got, err = run_case(module_path, case_id)
            detail = err or compare(want, got)
            results.append({"id": case_id, "rows": len(want), "passed": detail is None, "detail": detail})
            print(f"{'PASS' if detail is None else 'FAIL'} {case_id}" + (f" -- {detail}" if detail else ""),
                  flush=True)
    passed = sum(r["passed"] for r in results)
    summary = {"passed": passed, "total": len(results), "fraction": passed / len(results), "results": results}
    (LOG_DIR / "scenario_results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"\n{passed}/{len(results)} files passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
