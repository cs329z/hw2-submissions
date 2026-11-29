"""Verifier for lp-report-tieout.

Reward is the F1 of the agent's discrepancy list against the answer key.
A reported entry is a true positive when slide, entity and metric match a
planted discrepancy, both reported_value and correct_value are within one
unit of the last displayed digit of the key, and source matches the key. Everything else the agent lists
is a false positive; planted discrepancies it did not find are misses.

Writes reward to /logs/verifier/reward.txt and per-check detail to
/logs/verifier/details.json. Standard library only.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

OUTPUT = Path(os.environ.get("OUTPUT_PATH", "/app/output/discrepancies.json"))
KEY = Path(os.environ.get("KEY_PATH", "/tests/answer_key.json"))
LOGS = Path(os.environ.get("LOGS_DIR", "/logs/verifier"))
EPS = 1e-9


def norm_source(s: str) -> str:
    """Case-insensitive; tolerate a 'dataroom/' prefix and a '.txt' suffix on DR ids."""
    s = s.strip().lower()
    if s.startswith("dataroom/"):
        s = s[len("dataroom/"):]
    if s.startswith("dr-") and s.endswith(".txt"):
        s = s[:-4]
    return s


def load_entries(path: Path):
    """Return (entries, error). entries is a list of validated dicts."""
    if not path.exists():
        return [], "output file missing"
    try:
        data = json.loads(path.read_text())
    except Exception as exc:  # noqa: BLE001
        return [], f"invalid JSON: {exc}"
    if not isinstance(data, dict) or not isinstance(data.get("discrepancies"), list):
        return [], 'top level must be {"discrepancies": [...]}'
    entries, bad = [], 0
    for item in data["discrepancies"]:
        try:
            entries.append({
                "slide": int(item["slide"]),
                "entity": str(item["entity"]).strip(),
                "metric": str(item["metric"]).strip(),
                "reported_value": float(item["reported_value"]),
                "correct_value": float(item["correct_value"]),
                "source": str(item.get("source", "")).strip(),
            })
        except Exception:  # noqa: BLE001
            bad += 1
    return entries, (f"{bad} malformed entries ignored" if bad else None)


def score(entries, key):
    tol = key["tolerance"]
    planted = {(d["slide"], d["entity"], d["metric"]): d for d in key["discrepancies"]}
    seen, tp, fp, checks = set(), 0, 0, []
    for e in entries:
        k = (e["slide"], e["entity"], e["metric"])
        if k in seen:
            checks.append({"entry": k, "result": "duplicate ignored"})
            continue
        seen.add(k)
        d = planted.get(k)
        if d is None:
            fp += 1
            checks.append({"entry": k, "result": "false positive: not a planted discrepancy"})
            continue
        t = tol[k[2]] + EPS
        ok_correct = abs(e["correct_value"] - d["correct_value"]) <= t
        ok_reported = abs(e["reported_value"] - d["reported_value"]) <= t
        ok_source = norm_source(e["source"]) == norm_source(d["source"])
        if ok_correct and ok_reported and ok_source:
            tp += 1
            checks.append({"entry": k, "result": "true positive"})
        else:
            fp += 1
            problems = [name for name, ok in (("values", ok_correct and ok_reported), ("source", ok_source)) if not ok]
            checks.append({"entry": k, "result": "wrong " + "+".join(problems),
                           "got": [e["reported_value"], e["correct_value"], e["source"]],
                           "want": [d["reported_value"], d["correct_value"], d["source"]]})
    missed = [list(k) for k in planted if k not in {c["entry"] for c in checks if c["result"] == "true positive"}]
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / len(planted)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return f1, {"true_positives": tp, "false_positives": fp, "missed": missed,
                "precision": precision, "recall": recall, "f1": f1, "checks": checks}


def main() -> int:
    key = json.loads(KEY.read_text())
    entries, note = load_entries(OUTPUT)
    reward, detail = score(entries, key)
    detail["note"] = note
    LOGS.mkdir(parents=True, exist_ok=True)
    (LOGS / "details.json").write_text(json.dumps(detail, indent=2))
    (LOGS / "reward.txt").write_text(f"{reward:.4f}\n")
    print(json.dumps({k: v for k, v in detail.items() if k != "checks"}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
