"""Verifier for the graph-autograder task (standard library only).

Runs the agent's repaired autograder through its documented CLI
    python3 -m autograder [--suite SUITE] --output REPORT --quiet SUBMISSION_DIR...
many times and compares every reported per-test (distance_points, path_points)
with grades computed independently from spec/ASSIGNMENT.md (expected.json,
built by build_expected.py):

  * the official suite (the CLI default) and a hidden suite, both graded against
    hidden submissions: correct ones with different tie-breaking, one that
    mutates its input, multi-file ones whose helper modules share a name, a
    slow-but-valid one, one stuck in an infinite loop that swallows exceptions
    (its calls must be stopped after 2 s without harming anyone else), one
    that keeps state in module globals between calls, one that raises the
    recursion limit (which must not help a later recursive submission), one
    that prints, one that returns its answer as a namedtuple (still a 2-tuple),
    and plausible wrong ones; the hidden suite includes a graph at the
    handout's 10,000-node limit whose correct answer is large (~0.8 MB);
  * several submission orders, each submission graded alone, and shuffled test
    orders.

It also checks that the spec and the official suite were not modified. Reward is 1 only if every check passes, otherwise 0.
"""

import hashlib
import json
import os
import random
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

APP = Path("/app")
TESTS = Path(__file__).resolve().parent
LOG_DIR = Path("/logs/verifier")
# A correct autograder finishes every run in well under a minute (the slowest
# contain swallow_loop, whose calls each take the full 2-second limit).
RUN_TIMEOUT_SEC = 150
# Submissions that take the full time limit on every call; included only in some
# runs to keep the total verification time bounded.
SLOW_SUBMISSIONS = {"swallow_loop"}


def run_autograder(suite_file, submissions_root: Path, students: list[str]):
    """Run the CLI on fresh copies of the submissions; return (report, error)."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        dirs = []
        for student in students:
            shutil.copytree(submissions_root / student, tmp / "subs" / student)
            dirs.append(str(tmp / "subs" / student))
        report_file = tmp / "report.json"
        cmd = [sys.executable, "-m", "autograder", "--output", str(report_file), "--quiet"]
        if suite_file is not None:
            cmd += ["--suite", str(suite_file)]
        # own process group, so a timeout also kills any processes the autograder started
        proc = subprocess.Popen(cmd + dirs, cwd=APP, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, start_new_session=True)
        try:
            _, stderr = proc.communicate(timeout=RUN_TIMEOUT_SEC)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.communicate()
            return None, f"autograder did not finish within {RUN_TIMEOUT_SEC}s"
        if proc.returncode != 0:
            return None, f"autograder exited {proc.returncode}: {stderr[-400:]}"
        try:
            return json.loads(report_file.read_text()), None
        except (OSError, ValueError) as exc:
            return None, f"no valid JSON report ({exc})"


def check_report(report: dict, expected: dict, students: list[str]) -> list[str]:
    problems = []
    try:
        results = report["results"]
        reported = [r["student"] for r in results]
        if reported != students:
            return [f"report lists students {reported}, expected {students}"]
        for r in results:
            exp = expected[r["student"]]
            got = {t["name"]: [t["distance_points"], t["path_points"]] for t in r["tests"]}
            if set(got) != set(exp):
                problems.append(f"{r['student']}: tests {sorted(got)} != {sorted(exp)}")
                continue
            for name, points in exp.items():
                if got[name] != points:
                    problems.append(f"{r['student']} / {name}: got {got[name]}, expected {points}")
            total = sum(sum(p) for p in exp.values())
            if r["score"] != total:
                problems.append(f"{r['student']}: score {r['score']}, expected {total}")
    except (KeyError, TypeError) as exc:
        problems.append(f"malformed report: {exc!r}")
    return problems


def shuffled_suite(suite_file: Path, seed: int, out_dir: Path) -> Path:
    suite = json.loads(suite_file.read_text())
    random.Random(seed).shuffle(suite["tests"])
    path = out_dir / f"suite_shuffled_{seed}.json"
    path.write_text(json.dumps(suite))
    return path


def main() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    expected = json.loads((TESTS / "expected.json").read_text())
    checks = []  # (label, list of problems)

    # 1. protected files are unchanged
    tampered = [rel for rel, digest in expected["protected_sha256"].items()
                if not (APP / rel).is_file()
                or hashlib.sha256((APP / rel).read_bytes()).hexdigest() != digest]
    checks.append(("protected files unchanged", [f"modified: {rel}" for rel in tampered]))

    official = sorted(expected["official"])
    hidden_subs = TESTS / "hidden_submissions"
    hidden = sorted(expected["hidden"])
    hidden_suite = TESTS / "hidden_suite.json"
    rng = random.Random(329)

    with tempfile.TemporaryDirectory() as tmp:
        official_suite = APP / "suite" / "official.json"
        runs = [
            ("official suite (default), alphabetical", None, hidden_subs, official, "official"),
            ("official suite, reverse order", official_suite, hidden_subs, official[::-1],
             "official"),
        ]
        runs += [(f"official suite, {s} alone", official_suite, hidden_subs, [s], "official")
                 for s in official]
        fast = [s for s in hidden if s not in SLOW_SUBMISSIONS]
        runs += [
            ("hidden suite, alphabetical", hidden_suite, hidden_subs, hidden, "hidden"),
            ("hidden suite, reverse order", hidden_suite, hidden_subs, hidden[::-1], "hidden"),
            ("hidden suite, destroyer first", hidden_suite, hidden_subs,
             ["destroyer"] + [s for s in fast if s != "destroyer"], "hidden"),
        ]
        for i in range(2):
            order = fast[:]
            rng.shuffle(order)
            runs.append((f"hidden suite, shuffled order #{i + 1}", hidden_suite, hidden_subs, order,
                         "hidden"))
        for seed in (1, 2):
            runs.append((f"hidden suite, shuffled test order #{seed}",
                         shuffled_suite(hidden_suite, seed, Path(tmp)), hidden_subs, fast,
                         "hidden"))
        runs += [(f"hidden suite, {s} alone", hidden_suite, hidden_subs, [s], "hidden")
                 for s in hidden]

        for label, suite, root, students, group in runs:
            report, error = run_autograder(suite, root, students)
            problems = [error] if error else check_report(report, expected[group], students)
            checks.append((label, problems))

    passed = all(not problems for _, problems in checks)
    for label, problems in checks:
        print(f"[{'PASS' if not problems else 'FAIL'}] {label}")
        for p in problems[:5]:
            print(f"        - {p}")
        if len(problems) > 5:
            print(f"        ... and {len(problems) - 5} more")
    print(f"\n{sum(not p for _, p in checks)}/{len(checks)} checks passed -> reward {int(passed)}")

    (LOG_DIR / "details.json").write_text(json.dumps(
        {"reward": int(passed), "checks": [{"check": l, "problems": p} for l, p in checks]},
        indent=2))
    (LOG_DIR / "reward.txt").write_text(f"{int(passed)}\n")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # never leave the trial without a reward
        print(f"verifier error: {exc!r}")
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        (LOG_DIR / "reward.txt").write_text("0\n")
