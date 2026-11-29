#!/usr/bin/env python3
"""Print the report's outcome rows from dev/final-summary.json, so no number is retyped.

  uv run python tasks/coredns-dnsmasq-migration/dev/report_table.py
"""
import json
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
summary = json.loads((TASK / "dev/final-summary.json").read_text())
rows = summary["attempts"]


def cells(values):
    return " & ".join(str(v) for v in values) + " \\\\"


def reward(row):
    return "--" if row["reward"] is None else f'{row["reward"]:.0f}'


def differing(row):
    if row["mismatched_comparisons"] is None:
        return "--"
    return f'{row["mismatched_comparisons"]}/{row["completed_comparisons"]}'


print("Reward & " + cells(reward(r) for r in rows))
print("Differing comparisons & " + cells(differing(r) for r in rows))
print("Agent phase (s) & " + cells(f'{r["agent_phase_seconds"]:.1f}' for r in rows))
def model_calls(row):
    """API calls as counted by mini-SWE-agent itself (not Harbor's step count)."""
    path = TASK / "artifacts" / summary["job"] / row["trial"] / "agent" / "mini-swe-agent.trajectory.json"
    try:
        return json.loads(path.read_text())["info"]["model_stats"]["api_calls"]
    except (OSError, KeyError, ValueError):
        return "--"


print("Model calls & " + cells(model_calls(r) for r in rows))
print("Recorded cost (USD) & " + cells("--" if r["cost_usd"] is None else f'{r["cost_usd"]:.4f}' for r in rows))
print()
print("successes:", summary["successes"], "| total recorded cost:", round(summary["available_total_cost_usd"], 4),
      "| cost missing for attempts:", summary["cost_missing_attempts"])
for r in rows:
    print(r["attempt"], r["trial"], "| verifier:", r["verifier_status"], "|", r["verifier_stage"], "| exception:", r["exception_type"],
          "| classes:", r["mismatched_classes"])
