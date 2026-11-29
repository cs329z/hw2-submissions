"""Verifier for tally-port.

Runs the agent's /app/tally.py on every case in cases.json and compares
stdout, stderr and exit status with what the reference binary produced on the
same input (recorded at task-build time by dev/compute_expected.py). The
reward is 1 only if every case matches exactly, as the instruction states.

A per-feature breakdown is printed and saved to /logs/verifier/results.json.
Paths can be overridden with environment variables for local testing.
"""

import json
import os
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CANDIDATE = os.environ.get("TALLY_CANDIDATE", "/app/tally.py")
PYTHON = os.environ.get("TALLY_PYTHON", "/usr/local/bin/python3")
CASES = Path(os.environ.get("TALLY_CASES", HERE / "cases.json"))
LOG_DIR = Path(os.environ.get("TALLY_LOG_DIR", "/logs/verifier"))
REFERENCE_BINARY = Path("/app/bin/tally")
CASE_TIMEOUT_SEC = 20
TOTAL_BUDGET_SEC = 480
SHOW_FAILURES = 12


def write_reward(value, results):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    (LOG_DIR / "reward.txt").write_text("%d\n" % value)
    (LOG_DIR / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    print("reward: %d" % value)


def run_case(case, deadline):
    if time.monotonic() > deadline:
        return {"error": "verifier time budget exhausted"}
    with tempfile.TemporaryDirectory() as tmp:
        for name, content in case["files"].items():
            path = Path(tmp, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode("utf-8", "surrogateescape"))
        try:
            proc = subprocess.run(
                [PYTHON, "-I", "-S", str(HERE / "harness.py"), CANDIDATE] + case["args"],
                cwd=tmp,
                capture_output=True,
                timeout=CASE_TIMEOUT_SEC,
                env={"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8"},
            )
        except subprocess.TimeoutExpired:
            return {"error": "timed out after %ds" % CASE_TIMEOUT_SEC}
    return {
        "stdout": proc.stdout.decode("utf-8", "replace"),
        "stderr": proc.stderr.decode("utf-8", "replace"),
        "status": proc.returncode,
    }


def describe_failure(case, got):
    exp = case["expected"]
    lines = ["--- %s  args=%s" % (case["id"], case["args"])]
    if "error" in got:
        lines.append("    %s" % got["error"])
        return "\n".join(lines)
    for key in ("status", "stdout", "stderr"):
        if got[key] != exp[key]:
            lines.append("    %s differs" % key)
            lines.append("      expected: %r" % (exp[key][:400] if isinstance(exp[key], str) else exp[key]))
            lines.append("      got:      %r" % (got[key][:400] if isinstance(got[key], str) else got[key]))
    return "\n".join(lines)


def main():
    # The port must stand alone: delete the reference binary first.
    try:
        REFERENCE_BINARY.unlink()
    except OSError:
        pass

    if not Path(CANDIDATE).is_file():
        print("%s does not exist" % CANDIDATE)
        write_reward(0, {"passed": 0, "total": 0, "missing": True})
        return

    cases = json.loads(CASES.read_text())
    deadline = time.monotonic() + TOTAL_BUDGET_SEC
    by_tag = defaultdict(lambda: [0, 0])
    failures = []
    outcomes = {}
    for case in cases:
        got = run_case(case, deadline)
        ok = "error" not in got and got == case["expected"]
        outcomes[case["id"]] = ok
        for tag in case["tags"]:
            by_tag[tag][0] += ok
            by_tag[tag][1] += 1
        if not ok:
            failures.append(describe_failure(case, got))

    passed = sum(outcomes.values())
    print("passed %d of %d cases" % (passed, len(cases)))
    print("by feature tag (passed/total):")
    for tag in sorted(by_tag):
        print("  %-10s %3d/%-3d" % (tag, by_tag[tag][0], by_tag[tag][1]))
    if failures:
        print("\nfirst %d failures:" % min(SHOW_FAILURES, len(failures)))
        print("\n".join(failures[:SHOW_FAILURES]))

    results = {
        "passed": passed,
        "total": len(cases),
        "by_tag": {tag: {"passed": p, "total": t} for tag, (p, t) in sorted(by_tag.items())},
        "cases": outcomes,
    }
    write_reward(1 if passed == len(cases) else 0, results)


if __name__ == "__main__":
    sys.exit(main())
