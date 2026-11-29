"""Hidden conformance tests for logq-spec-v2.

Every expected result in cases.json was produced by dashq, the dashboard's
query engine, so these tests check that logq behaves exactly like the
dashboard. The task passes (reward 1) only when every case passes; the
per-area summary shows partial progress.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import traceback
from collections import defaultdict

APP = os.environ.get("LOGQ_APP", "/app")  # overridable for local checks
REWARD = os.environ.get("LOGQ_REWARD", "/logs/verifier/reward.txt")
CASES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cases.json")
sys.path.insert(0, APP)


def run_cli(args, stdin):
    env = dict(os.environ, PYTHONPATH=APP)
    proc = subprocess.run([sys.executable, "-m", "logq", *args], input=stdin, capture_output=True,
                          text=True, cwd=APP, env=env, timeout=30)
    return proc.returncode, proc.stdout, proc.stderr


def main() -> int:
    with open(CASES, encoding="utf-8") as handle:
        cases = json.load(handle)
    results = defaultdict(lambda: [0, 0])
    failures = []

    def record(area, label, fn):
        results[area][1] += 1
        try:
            fn()
            results[area][0] += 1
        except Exception as error:  # noqa: BLE001 - any failure fails the case
            failures.append(f"[{area}] {label}: {type(error).__name__}: {error}")

    try:
        import logq
    except Exception:
        print("could not import logq:\n" + traceback.format_exc())
        return 0

    compiled = {}

    def compile_once(query):
        if query not in compiled:
            compiled[query] = logq.compile(query)
        return compiled[query]

    for case in cases["match"]:
        def run(case=case):
            got = compile_once(case["query"]).matches(case["record"])
            assert got is case["expected"], f"got {got!r}, expected {case['expected']!r}"
        record(case["area"], f"{case['query']!r} on {json.dumps(case['record'], ensure_ascii=False)}", run)

    for case in cases["error"]:
        def run(case=case):
            column = case["column"]
            try:
                logq.compile(case["query"])
            except logq.QueryError as error:
                got = getattr(error, "column", None)
                assert got == column, f"column {got!r}, expected {column}"
                assert str(error).startswith(f"column {column}: "), f"str(error) = {str(error)!r}"
                return
            raise AssertionError("no QueryError raised")
        record(case["area"], f"{case['query']!r} -> column {case['column']}", run)

    def matching_never_raises():
        f = logq.compile("a > 1 and b ~ \"x*\"")
        for rec in [{"a": "x"}, {}, {"a": [None, {}]}, {"a": None, "b": 5}]:
            assert f.matches(rec) is False
        assert logq.matches("a = 1", {"a": 1}) is True
    record("errors", "matching never raises", matching_never_raises)

    with tempfile.TemporaryDirectory() as tmp:
        for index, case in enumerate(cases["cli"]):
            def run(case=case, index=index):
                files = {"missing": os.path.join(tmp, "missing.log")}
                for key, text in case["files"].items():
                    files[key] = os.path.join(tmp, f"{index}-{key}.log")
                    with open(files[key], "w", encoding="utf-8") as handle:
                        handle.write(text)
                args = [a.format(**files) for a in case["args"]]
                code, out, err = run_cli(args, case["stdin"])
                assert code == case["exit"], f"exit {code}, expected {case['exit']}; stderr={err[-300:]!r}"
                assert out == case["stdout"], f"stdout {out[:600]!r}, expected {case['stdout'][:600]!r}"
                if case["error_column"] is not None:
                    want = f"error: column {case['error_column']}: "
                    assert want in err, f"stderr {err!r} lacks {want!r}"
            area = "cli fuzz" if case["name"].startswith("fuzz cli") else "cli"
            record(area, case["name"], run)

    passed = sum(p for p, _ in results.values())
    total = sum(t for _, t in results.values())
    print(f"{'area':<16} passed")
    for area in sorted(results):
        p, t = results[area]
        print(f"{area:<16} {p}/{t}")
    print(f"{'total':<16} {passed}/{total}\n")
    for failure in failures[:200]:
        print("FAIL", failure)
    if len(failures) > 200:
        print(f"... and {len(failures) - 200} more failures")
    return 1 if passed == total else 0


if __name__ == "__main__":
    reward = main()
    with open(REWARD, "w") as handle:
        handle.write(f"{reward}\n")
