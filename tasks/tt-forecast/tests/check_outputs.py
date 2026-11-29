"""Verifier for tt-forecast: score the agent's win probabilities on the hidden results.

Reward 1 if /app/output/predictions.csv
  - has a match_id column and a p_a column (header case and column order don't matter),
  - gives exactly one probability for every upcoming match and no other rows,
  - every probability is a finite number in [0, 1],
  - and the log loss over all upcoming matches is at most TARGET.
Otherwise reward 0. Log loss = mean of -ln(p) for the player who won, with p clipped
to [1e-6, 1 - 1e-6]. A report with the score is written to /logs/verifier/report.json.
Standard library only.
"""
import csv, json, math, os
from pathlib import Path

TARGET = 0.492
OUTPUT = Path(os.environ.get("CHECK_OUTPUT_DIR", "/app/output"))
LOGS = Path(os.environ.get("CHECK_LOGS_DIR", "/logs/verifier"))
TESTS = Path(__file__).resolve().parent

def check():
    report = {"target": TARGET, "errors": []}
    answers = {r["match_id"]: int(r["a_won"]) for r in csv.DictReader(open(TESTS / "answers.csv", newline=""))}
    report["expected_matches"] = len(answers)
    path = OUTPUT / "predictions.csv"
    if not path.is_file():
        report["errors"].append("missing /app/output/predictions.csv"); return report
    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    if not rows:
        report["errors"].append("empty file"); return report
    head = [h.strip().lower() for h in rows[0]]
    if "match_id" not in head or "p_a" not in head:
        report["errors"].append(f"need columns match_id and p_a, got {rows[0]}"); return report
    im, ip = head.index("match_id"), head.index("p_a")
    preds = {}
    for row in rows[1:]:
        if not any(c.strip() for c in row):
            continue
        mid = row[im].strip()
        try:
            p = float(row[ip])
        except (ValueError, IndexError):
            report["errors"].append(f"not a number for {mid}"); continue
        if not math.isfinite(p) or not 0 <= p <= 1:
            report["errors"].append(f"probability out of range for {mid}: {p}")
        if mid in preds:
            report["errors"].append(f"duplicate {mid}")
        preds[mid] = p
    missing, extra = set(answers) - set(preds), set(preds) - set(answers)
    report["missing"], report["extra"] = len(missing), len(extra)
    if missing: report["errors"].append(f"{len(missing)} upcoming matches have no prediction")
    if extra: report["errors"].append(f"{len(extra)} rows are not upcoming matches")
    scored = [(min(max(preds[m], 1e-6), 1 - 1e-6), y) for m, y in answers.items() if m in preds and math.isfinite(preds[m])]
    if scored:
        report["log_loss"] = round(-sum(math.log(p if y else 1 - p) for p, y in scored) / len(scored), 5)
        report["accuracy"] = round(sum((p > 0.5) == bool(y) for p, y in scored) / len(scored), 4)
    return report

def main():
    LOGS.mkdir(parents=True, exist_ok=True)
    report = check()
    ok = not report["errors"] and report.get("log_loss", 9) <= TARGET
    report["reward"] = 1 if ok else 0
    (LOGS / "report.json").write_text(json.dumps(report, indent=2))
    (LOGS / "reward.txt").write_text(f"{report['reward']}\n")
    print(json.dumps(report, indent=2)[:2000])

if __name__ == "__main__":
    main()
