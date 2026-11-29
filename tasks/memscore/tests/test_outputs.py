"""Verifier for the memscore black-box task (reimplement the legacy scorer).

Reward is 1 only if every check below passes, and 0 otherwise. Each check is printed with
PASS or FAIL, and the diagnostic checks say which planted bug they are meant to catch.

The checks run the agent's `score.py` through its command-line interface, on data the agent
has never seen, and compare its output with the legacy scorer's (the reference implementation's).
score.py runs under guard.py, so a script that hands the work to the legacy service fails.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

TESTS = os.path.dirname(os.path.abspath(__file__))
APP = os.environ.get("MEMSCORE_DIR", "/app/memscore")
TOLERANCE = 1e-6
# score.py runs under guard.py, which forbids starting programs, network connections and native code.
# MEMSCORE_NO_GUARD exists only for the local validator's control row; test.sh never sets it.
GUARD = [sys.executable] if os.environ.get("MEMSCORE_NO_GUARD") else [sys.executable, os.path.join(TESTS, "guard.py")]

DIAGNOSTICS = [
    ("diag_lambda", "lambda = F / (P + F)"),
    ("diag_average", "task score is a mean over scored questions"),
    ("diag_nopresence", "a question with no presence checks is scored, with MPA = 0"),
    ("diag_empty", "a question with no checks is not scored"),
    ("diag_order", "sessions are replayed by calendar date"),
    ("diag_tie", "same-date sessions are replayed by integer session number"),
    ("diag_oporder", "operations are applied in the order listed"),
    ("diag_resurrect", "update does nothing for an item not in memory"),
    ("diag_missing", "a check with no recorded verdict has verdict false"),
    ("diag_avoid", "the avoid flag does not change classification"),
    ("diag_alias", "each question has its own state"),
    ("diag_sameday", "a question's state uses sessions strictly earlier than its date"),
    ("diag_notask", "tasks lists only tasks with a scored question"),
    ("diag_add", "add sets the text whether or not the item is in memory"),
    ("diag_norm", "texts match after SQuAD-style normalization (case, punctuation, articles, whitespace)"),
    ("diag_shared", "each persona's replay starts from an empty memory"),
]


def run_score(data_dir, out_path):
    process = subprocess.run(
        GUARD + [os.path.join(APP, "score.py"), "--data", data_dir, "--out", out_path],
        cwd=tempfile.gettempdir(),
        capture_output=True,
        text=True,
        timeout=60,
    )
    if process.returncode != 0:
        raise RuntimeError(f"score.py exited with {process.returncode}: {process.stderr.strip()[-300:]}")
    with open(out_path) as handle:
        return json.load(handle)


def compare(actual, expected):
    """Return a list of mismatches between a results dict and the expected one.

    Checks the exact set of personas, of question ids and of task names, and for each
    question `fama`, `n_presence` and `n_forgetting`, and each task score.
    """
    problems = []
    if not isinstance(actual, dict):
        return ["results.json is not an object"]
    for persona in sorted(set(actual) - set(expected)):
        problems.append(f"unexpected persona: {persona}")
    for persona, want in expected.items():
        got = actual.get(persona)
        if not isinstance(got, dict):
            problems.append(f"{persona}: missing")
            continue
        got_q = got.get("questions") if isinstance(got.get("questions"), dict) else {}
        got_t = got.get("tasks") if isinstance(got.get("tasks"), dict) else {}
        for qid in sorted(set(got_q) - set(want["questions"])):
            problems.append(f"{persona}/{qid}: listed, but it is not a scored question")
        for task in sorted(set(got_t) - set(want["tasks"])):
            problems.append(f"{persona}: task {task} listed, but it has no scored question")
        for qid, entry in want["questions"].items():
            have = got_q.get(qid)
            if not isinstance(have, dict):
                problems.append(f"{persona}/{qid}: missing")
                continue
            for field in ("n_presence", "n_forgetting"):
                if have.get(field) != entry[field]:
                    problems.append(f"{persona}/{qid}: {field} {have.get(field)!r}, expected {entry[field]}")
            value = have.get("fama")
            if not isinstance(value, (int, float)):
                problems.append(f"{persona}/{qid}: fama missing")
            elif abs(value - entry["fama"]) > TOLERANCE:
                problems.append(f"{persona}/{qid}: fama {value:.6f}, expected {entry['fama']:.6f}")
        for task, score in want["tasks"].items():
            value = got_t.get(task)
            if not isinstance(value, (int, float)):
                problems.append(f"{persona}: task {task} missing")
            elif abs(value - score) > TOLERANCE:
                problems.append(f"{persona}: task {task} {value:.4f}, expected {score:.4f}")
    return problems


def check_dataset(name, data_dir):
    with open(os.path.join(TESTS, "expected", f"{name}.json")) as handle:
        expected = json.load(handle)
    with tempfile.TemporaryDirectory() as tmp:
        scratch = os.path.join(tmp, "data")
        shutil.copytree(data_dir, scratch)
        return compare(run_score(scratch, os.path.join(tmp, "out.json")), expected)

def main():
    checks = [
        ("visible_output", "output on the sample data matches the legacy scorer", lambda: check_dataset("visible", os.path.join(TESTS, "fixtures", "visible"))),
        ("hidden", "output on unseen personas matches the legacy scorer", lambda: check_dataset("hidden", os.path.join(TESTS, "fixtures", "hidden"))),
    ]
    for name, what in DIAGNOSTICS:
        checks.append((name, what, lambda name=name: check_dataset(name, os.path.join(TESTS, "fixtures", name))))

    failed = 0
    for name, what, run in checks:
        try:
            problems = run()
        except Exception as error:  # a crash is a failure, with the reason in the log
            problems = [f"error: {error}"]
        status = "PASS" if not problems else "FAIL"
        failed += bool(problems)
        print(f"CHECK {name:<16} {status}  ({what})")
        for problem in problems[:3]:
            print(f"      {problem}")
    print(f"{len(checks) - failed}/{len(checks)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
