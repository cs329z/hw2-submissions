"""Check that /app/history pins down the three practices RULES.md leaves unwritten.

Run from the repo root:  python3 tasks/bank-reconciliation/tools/identify.py

Enumerates hypotheses for the unwritten practices
  * posting window: 1-7 days, counted as business days (holidays excluded), weekdays
    (holidays ignored) or calendar days;
  * wire fee cap: from $5 to $100;
  * wire allocation: optimal (max pairs, then min total fee), greedy smallest fee per
    invoice, greedy earliest-posted wire per invoice, or cheapest pair first;
runs the parameterised reference on the three history months, keeps every hypothesis that
reproduces all three signed-off answers, and checks that the surviving hypotheses all give
the expected answer on every hidden month. If they do, nothing about the grading depends on
a choice the history leaves open.
"""

import importlib.util
import itertools
import json
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ref", TASK / "solution" / "reconcile.py")
ref = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ref)


def run(folder: Path, **h) -> dict:
    return ref.reconcile(folder / "ledger.csv", folder / "bank.csv", folder / "rates.csv",
                         folder / "holidays.txt", **h)


history = sorted((TASK / "environment" / "app" / "history").iterdir())
answers = {m: json.loads((m / "signed_off_matches.json").read_text()) for m in history}
hidden = sorted((TASK / "tests" / "hidden").iterdir())

H = [dict(window=w, day_mode=dm, fee_cap_cents=cap, allocation=al)
     for w, dm, cap, al in itertools.product(
         range(1, 8), ["business", "weekdays", "calendar"],
         [500, 1000, 1500, 2000, 2500, 2900, 2950, 2999, 3000, 3050, 3100, 3200, 3249, 3250, 3500, 4500, 5000, 10000],
         ["optimal", "greedy-smallest-fee", "greedy-earliest-posted", "cheapest-pair-first"])]

survivors, killed_by = [], {}
for h in H:
    for m in history:
        if run(m, **h) != answers[m]:
            killed_by[m.name] = killed_by.get(m.name, 0) + 1
            break
    else:
        survivors.append(h)

print(f"{len(H)} hypotheses; {len(survivors)} reproduce all {len(history)} history months")
print("first history month each rejected hypothesis fails on:", killed_by)
for h in survivors:
    print("  survivor:", h)

ok = True
for m in hidden:
    want = json.loads((m / "expected.json").read_text())
    for h in survivors:
        if run(m, **h) != want:
            ok = False
            print(f"  AMBIGUOUS: {h} disagrees with the expected answer on {m.name}")
print("identifiable: every surviving hypothesis gives the expected answer on every hidden month"
      if ok else "NOT identifiable")
