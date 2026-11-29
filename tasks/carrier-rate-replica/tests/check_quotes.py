#!/usr/bin/env python3
"""Verifier for carrier-rate-replica.

1. Shuts the legacy API down (so the replica cannot depend on it).
2. Rejects replicas whose source uses networking or launches processes.
3. Imports /app/rating/quote.py in a child process and runs it on 600 hidden
   requests; every {"zone", "total_cents"} must equal the legacy API's response.

Reward 1 only if all 600 match; otherwise 0. Mismatch statistics are printed and
saved to details.json.
"""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = Path(os.environ.get("APP_DIR", "/app"))
LOG_DIR = Path(os.environ.get("LOG_DIR", "/logs/verifier"))
API = os.environ.get("LEGACY_API", "http://legacy-rates:8080")
FORBIDDEN_MODULES = {"socket", "http", "urllib", "urllib3", "requests", "httpx", "aiohttp", "subprocess",
                     "pty", "ctypes", "multiprocessing", "asyncio", "ssl", "ftplib", "xmlrpc"}
FORBIDDEN_CALLS = {"system", "popen", "execv", "execve", "execl", "execlp", "execvp", "spawnv", "spawnl",
                   "posix_spawn", "posix_spawnp", "fork", "__import__", "import_module"}


def scan(source: str) -> list[str]:
    """Imports of networking/process modules, process-launching calls, or the API's address."""
    problems = []
    tree = ast.parse(source)
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                docstrings.add(id(first.value))  # documentation may mention the API
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
        else:
            names = []
        for name in names:
            if name.split(".")[0] in FORBIDDEN_MODULES:
                problems.append(f"line {node.lineno}: imports {name}")
        if isinstance(node, ast.Call):
            func = node.func
            attr = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
            if attr in FORBIDDEN_CALLS:
                problems.append(f"line {node.lineno}: calls {attr}()")
        if isinstance(node, ast.Constant) and id(node) not in docstrings and isinstance(node.value, str) and re.search(r"legacy-rates[:/]|https?://", node.value):
            problems.append(f"line {node.lineno}: references the legacy API")
    return problems

RUNNER = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
from rating.quote import quote
cases = json.load(open(sys.argv[2]))
out = []
for c in cases:
    try:
        r = quote(json.loads(json.dumps(c["request"])))
        out.append({"zone": r.get("zone"), "total_cents": r.get("total_cents")})
    except Exception as exc:
        out.append({"error": f"{type(exc).__name__}: {exc}"})
json.dump(out, open(sys.argv[3], "w"))
"""


def shutdown_legacy() -> str:
    token = (HERE / "shutdown_token.txt").read_text().strip()
    try:
        req = urllib.request.Request(f"{API}/__shutdown", data=b"{}", method="POST", headers={"X-Token": token})
        urllib.request.urlopen(req, timeout=5).read()
        return "legacy API shut down"
    except Exception as exc:
        return f"legacy API not reachable ({type(exc).__name__})"


def main() -> int:
    details: dict = {"shutdown": shutdown_legacy()}
    print(details["shutdown"])

    violations = []
    for src in sorted((APP / "rating").rglob("*")):
        if src.is_file() and src.suffix != ".py" and src.suffix not in (".json", ".csv", ".txt", ".md") and "__pycache__" not in src.parts:
            violations.append(f"{src.relative_to(APP)}: non-source file in the replica package")
        if src.suffix != ".py" or "__pycache__" in src.parts:
            continue
        try:
            problems = scan(src.read_text(errors="replace"))
        except SyntaxError as exc:
            problems = [f"syntax error: {exc}"]
        violations += [f"{src.relative_to(APP)} {p}" for p in problems]
    details["violations"] = violations
    for v in violations[:10]:
        print(f"[FAIL] not allowed in the replica: {v}")

    out_path = LOG_DIR / "replica_outputs.json"
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [sys.executable, "-c", RUNNER, str(APP), str(HERE / "cases.json"), str(out_path)],
        capture_output=True, text=True, timeout=240,
    )
    cases = json.loads((HERE / "cases.json").read_text())
    if proc.returncode != 0 or not out_path.exists():
        print(f"[FAIL] replica crashed: {proc.stderr.strip()[-600:]}")
        outputs = [{"error": "crash"}] * len(cases)
    else:
        outputs = json.loads(out_path.read_text())

    zone_ok = total_ok = 0
    mismatches = []
    for case, got in zip(cases, outputs):
        want = case["expected"]
        z = got.get("zone") == want["zone"]
        t = got.get("total_cents") == want["total_cents"]
        zone_ok += z
        total_ok += z and t
        if not (z and t):
            mismatches.append({"request": case["request"], "expected": want, "got": got})
    n = len(cases)
    print(f"zone correct: {zone_ok}/{n}; zone+total correct: {total_ok}/{n}")
    for m in mismatches[:5]:
        print(f"  expected {m['expected']} got {m['got']} for {json.dumps(m['request'])[:200]}")

    reward = 1 if (total_ok == n and not violations) else 0
    print(f"reward={reward}")
    details.update(zone_correct=zone_ok, all_correct=total_ok, n=n, mismatch_examples=mismatches[:25])
    (LOG_DIR / "details.json").write_text(json.dumps({"reward": reward, **details}, indent=2))
    (LOG_DIR / "reward.txt").write_text(f"{reward}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
