"""Verifier for bank-reconciliation.

Runs the agent's /app/reconcile.py on four months of statement data the agent has never
seen (tests/hidden/*: three ordinary months and one high-volume month of ~100,000 rows) and compares every outcome with the expected answer.

An *outcome* is what the output says about one record: for each ledger entry, the set of
bank rows it is matched to (or "unmatched"); for each bank row, the ledger entry it is
matched to (or "unmatched").

The script the agent starts with already gets most outcomes right, so, as with SWE-bench's
FAIL_TO_PASS / PASS_TO_PASS tests, the outcomes are split using legacy_wrong.json (written
by tools/baseline.py):
    F = outcomes the starting script gets wrong,  P = outcomes it already gets right.
Per month:  score = (fraction of F now correct) * (fraction of P still correct).
            0 if the script fails, times out (120 s per month), or writes output that is not the JSON object
            described in RULES.md (unknown or repeated ids, unmatched lists that are not
            exactly the ids its own matches leave unused). Unsorted lists cost 0.05.
Reward:     the mean of the month scores. The unmodified starting script scores 0; a script
            that follows RULES.md exactly scores 1.
"""

import csv
import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

HIDDEN = Path("/tests/hidden")
SCRIPT = Path("/app/reconcile.py")
LOGS = Path("/logs/verifier")
INPUTS = ("ledger.csv", "bank.csv", "rates.csv", "holidays.txt")
TIME_LIMIT = 120  # seconds per month; the instruction promises 60 s, this leaves a 2x margin


def ids(folder: Path):
    with open(folder / "ledger.csv", newline="") as f:
        lids = {r["entry_id"] for r in csv.DictReader(f)}
    with open(folder / "bank.csv", newline="") as f:
        bids = {r["txn_id"] for r in csv.DictReader(f)}
    return lids, bids


def outcomes(result: dict, lids: set, bids: set) -> dict:
    """Outcome of every ledger entry and bank row under a (validated) result."""
    out = {f"L:{i}": "unmatched" for i in lids}
    out.update({f"B:{i}": "unmatched" for i in bids})
    for m in result["matches"]:
        out[f"L:{m['ledger_id']}"] = ",".join(sorted(m["bank_ids"]))
        for b in m["bank_ids"]:
            out[f"B:{b}"] = m["ledger_id"]
    return out


def validate(got, lids: set, bids: set) -> bool:
    """Raise AssertionError if the output is not a well-formed result; return whether lists are sorted."""
    assert isinstance(got, dict) and set(got) == {"matches", "unmatched_ledger", "unmatched_bank"}
    seen_l, used = set(), []
    for m in got["matches"]:
        assert isinstance(m, dict) and isinstance(m.get("ledger_id"), str) and isinstance(m.get("bank_ids"), list)
        assert m["bank_ids"] and all(isinstance(b, str) for b in m["bank_ids"]), "empty or non-string bank_ids"
        assert m["ledger_id"] not in seen_l, f"ledger id {m['ledger_id']} matched twice"
        seen_l.add(m["ledger_id"])
        used += m["bank_ids"]
    assert len(used) == len(set(used)), "a bank id is used in more than one match"
    ul, ub = got["unmatched_ledger"], got["unmatched_bank"]
    assert len(ul) == len(set(ul)) and len(ub) == len(set(ub)), "duplicate ids in unmatched lists"
    assert seen_l <= lids and set(used) <= bids, "unknown ids in matches"
    assert set(ul) == lids - seen_l, "unmatched_ledger is not the set of ledger ids left unmatched"
    assert set(ub) == bids - set(used), "unmatched_bank is not the set of bank ids left unmatched"
    ledger_order = [m["ledger_id"] for m in got["matches"]]
    return (ul == sorted(ul) and ub == sorted(ub) and ledger_order == sorted(ledger_order)
            and all(m["bank_ids"] == sorted(m["bank_ids"]) for m in got["matches"]))


def score_month(name: str, inputs: Path, expected: dict, legacy_wrong: list, lids: set, bids: set) -> dict:
    out = inputs / "out.json"
    cmd = ["python3", str(SCRIPT)] + [x for k, fn in zip(("ledger", "bank", "rates", "holidays"), INPUTS)
                                      for x in (f"--{k}", str(inputs / fn))] + ["--out", str(out)]
    res = {"month": name, "score": 0.0}
    started = time.time()
    try:
        p = subprocess.run(cmd, cwd="/app", capture_output=True, text=True, timeout=TIME_LIMIT)
    except subprocess.TimeoutExpired:
        res["error"] = f"timed out after {TIME_LIMIT} s"
        return res
    if p.returncode != 0:
        res["error"] = f"exit code {p.returncode}: {p.stderr[-1500:]}"
        return res
    try:
        got = json.loads(out.read_text())
        is_sorted = validate(got, lids, bids)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, AssertionError) as e:
        res["error"] = f"invalid output: {e!r}"
        return res

    want = outcomes(expected, lids, bids)
    have = outcomes(got, lids, bids)
    F = set(legacy_wrong)
    P = set(want) - F
    fixed = sum(have[k] == want[k] for k in F)
    kept = sum(have[k] == want[k] for k in P)
    score = (fixed / len(F) if F else 1.0) * (kept / len(P) if P else 1.0)
    res.update(seconds=round(time.time() - started, 1),
               score=round(max(0.0, score - 0.05 * (not is_sorted)), 4),
               fixed=f"{fixed}/{len(F)}", kept=f"{kept}/{len(P)}", sorted=is_sorted,
               still_wrong=sorted(k for k in F if have[k] != want[k])[:200],
               broken=sorted(k for k in P if have[k] != want[k])[:200])
    return res


def main() -> None:
    LOGS.mkdir(parents=True, exist_ok=True)
    months = sorted(p for p in HIDDEN.iterdir() if p.is_dir())
    # Read the answers into memory and delete them before running agent code.
    expected = {m.name: json.loads((m / "expected.json").read_text()) for m in months}
    legacy = {m.name: json.loads((m / "legacy_wrong.json").read_text()) for m in months}
    for m in months:
        (m / "expected.json").unlink()
        (m / "legacy_wrong.json").unlink()

    results = []
    if not SCRIPT.is_file():
        results = [{"month": m.name, "score": 0.0, "error": "/app/reconcile.py does not exist"} for m in months]
    else:
        for m in months:
            work = Path(tempfile.mkdtemp(prefix="recon_"))
            for fn in INPUTS:
                shutil.copy(m / fn, work / fn)
            lids, bids = ids(work)
            results.append(score_month(m.name, work, expected[m.name], legacy[m.name], lids, bids))

    reward = round(sum(r["score"] for r in results) / len(results), 4)
    (LOGS / "details.json").write_text(json.dumps({"reward": reward, "months": results}, indent=2))
    for r in results:
        print(json.dumps(r))
    print(f"reward = {reward}")
    (LOGS / "reward.txt").write_text(f"{reward}\n")


if __name__ == "__main__":
    main()
