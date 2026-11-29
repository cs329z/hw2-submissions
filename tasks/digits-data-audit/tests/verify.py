"""Verifier for digits-data-audit.

Runs the agent's /app/audit.py on the delivered dataset and on three hidden datasets drawn from
the documented generator, and compares each output with that dataset's answer key. Reward is 1 only
if every output is exactly right: every leak with its source, every swapped image with its correct
label, and nothing else. Per-dataset precision and recall go to /logs/verifier/details.json.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import generate  # noqa: E402

APP = Path(os.environ.get("APP_DIR", "/app"))
LOGS = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
KEY = Path(__file__).with_name("answer_key.json")
TIMEOUT = 300  # seconds per dataset; the reference auditor needs about 1

# Hidden datasets: fixed seeds and configurations chosen to cover the documented ranges.
HIDDEN = {
    "hidden_three_swaps": (7101, generate.Config(
        swaps={"ann_02": (3, 8), "ann_05": (0, 6), "ann_12": (2, 5)}, faint={"ann_09": 0.25}, n_leaks=12)),
    "hidden_no_swaps_no_leaks": (7202, generate.Config(swaps={}, faint={"ann_04": 0.4, "ann_10": 0.5}, n_leaks=0)),
    "hidden_many_leaks": (7303, generate.Config(swaps={"ann_01": (5, 9)}, faint={}, n_leaks=40)),
}


def parse(audit):
    """Return (leaks, mislabeled) as sets of tuples, or raise ValueError on a malformed file."""
    if not isinstance(audit, dict) or not isinstance(audit.get("leaks"), list) or not isinstance(audit.get("mislabeled"), list):
        raise ValueError('output must be an object with "leaks" and "mislabeled" lists')
    leaks, mislabeled = set(), set()
    for entry in audit["leaks"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("test_id"), str) or not isinstance(entry.get("train_id"), str):
            raise ValueError(f"bad leaks entry {entry!r}: needs string test_id and train_id")
        leaks.add((entry["test_id"], entry["train_id"]))
    for entry in audit["mislabeled"]:
        label = entry.get("correct_label") if isinstance(entry, dict) else None
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str) or isinstance(label, bool) or not isinstance(label, int):
            raise ValueError(f"bad mislabeled entry {entry!r}: needs string id and integer correct_label")
        mislabeled.add((entry["id"], label))
    return leaks, mislabeled


def score(found, expected):
    hit = len(found & expected)
    return {"exact": found == expected, "correct": hit, "expected": len(expected),
            "extra": len(found - expected), "missed": len(expected - found)}


def audit_one(train_path, test_path, key, tmp):
    """Run /app/audit.py on one dataset and score it against its key."""
    out = tmp / "out.json"
    out.unlink(missing_ok=True)
    try:
        r = subprocess.run(
            [sys.executable, str(APP / "audit.py"), "--train", str(train_path), "--test", str(test_path), "--out", str(out)],
            cwd=APP, capture_output=True, text=True, timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return {"passed": False, "error": f"audit.py took longer than {TIMEOUT}s"}
    if r.returncode != 0:
        return {"passed": False, "error": f"audit.py exited with {r.returncode}: {r.stderr[-1500:]}"}
    try:
        leaks, mislabeled = parse(json.loads(out.read_text()))
    except FileNotFoundError:
        return {"passed": False, "error": "audit.py did not write the --out file"}
    except (json.JSONDecodeError, ValueError) as exc:
        return {"passed": False, "error": f"could not read audit.py output: {exc}"}
    result = {
        "leaks": score(leaks, {(e["test_id"], e["train_id"]) for e in key["leaks"]}),
        "mislabeled": score(mislabeled, {(e["id"], e["correct_label"]) for e in key["mislabeled"]}),
    }
    result["passed"] = result["leaks"]["exact"] and result["mislabeled"]["exact"]
    return result


def main():
    LOGS.mkdir(parents=True, exist_ok=True)
    details = {}
    if not (APP / "audit.py").exists():
        details["error"] = "/app/audit.py does not exist"
    else:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            details["delivered"] = audit_one(APP / "data/train.npz", APP / "data/test.npz", json.loads(KEY.read_text()), tmp)
            for name, (seed, cfg) in HIDDEN.items():
                train, test, key = generate.generate(seed, cfg)
                generate.save(train, tmp / f"{name}_train.npz")
                generate.save(test, tmp / f"{name}_test.npz")
                details[name] = audit_one(tmp / f"{name}_train.npz", tmp / f"{name}_test.npz", key, tmp)

    for name, d in details.items():
        if name == "error":
            print(f"[FAIL] {d}")
        elif "error" in d:
            print(f"[FAIL] {name}: {d['error']}")
        else:
            parts = ", ".join(f"{p} {d[p]['correct']}/{d[p]['expected']} (+{d[p]['extra']} extra)" for p in ("leaks", "mislabeled"))
            print(f"[{'PASS' if d['passed'] else 'FAIL'}] {name}: {parts}")
    reward = int("error" not in details and all(d["passed"] for d in details.values()))
    (LOGS / "details.json").write_text(json.dumps(details, indent=2))
    (LOGS / "reward.txt").write_text(f"{reward}\n")
    print(f"reward: {reward}")


if __name__ == "__main__":
    main()
