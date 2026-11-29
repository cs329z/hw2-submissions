#!/usr/bin/env python3
"""Append one Harbor job to the v2 attempt ledger from its recorded artifacts.

  uv run python tasks/coredns-dnsmasq-migration/dev/ledger.py development artifacts/development/pilot-1 "purpose"
  uv run python tasks/coredns-dnsmasq-migration/dev/ledger.py final artifacts/coredns-dnsmasq-migration-gemini "purpose"

Nothing is inferred: rewards, usage, exceptions and times are copied from the job.
A job already in the ledger is refused, so an entry is never rewritten.
"""
import json
import subprocess
import sys
from pathlib import Path

from freeze import snapshot
from summarize import summarize

TASK = Path(__file__).resolve().parents[1]
LEDGER = TASK / "dev/attempt-ledger.json"


def main():
    allocation, job, purpose = sys.argv[1], sys.argv[2], sys.argv[3]
    changes = sys.argv[4] if len(sys.argv) > 4 else None
    assert allocation in ("development", "final")
    ledger = json.loads(LEDGER.read_text())
    if any(entry["job"] == job for entry in ledger["attempts"]):
        raise SystemExit(f"{job} is already recorded")
    summary = summarize(TASK / job)
    config = json.loads((TASK / job / "config.json").read_text())
    commit = subprocess.run(["git", "rev-parse", "HEAD"], text=True, capture_output=True, cwd=TASK).stdout.strip()
    entry = {
        "allocation": allocation, "job": job, "purpose": purpose,
        "changes_since_previous_attempt": changes,
        "recorded_at_commit": commit,
        "task_input_identity": snapshot()["sha256"],
        "settings": {"agent_import_path": config["agents"][0].get("import_path"),
                     "model": config["agents"][0].get("model_name"),
                     "n_attempts": config.get("n_attempts", 1), "n_concurrent": config["n_concurrent_trials"],
                     "agent_timeout_sec": snapshot()["settings"]["agent_timeout_sec"],
                     "verifier_timeout_sec": snapshot()["settings"]["verifier_timeout_sec"]},
        "fresh_model_attempts": len(summary["attempts"]),
        "trials": [{key: row[key] for key in ("trial", "reward", "verifier_status", "verifier_stage",
                                               "completed_comparisons", "mismatched_comparisons",
                                               "mismatched_classes", "exception_type", "agent_phase_seconds",
                                               "whole_trial_seconds", "input_tokens", "output_tokens",
                                               "cached_tokens", "cost_usd", "started_at", "finished_at")}
                   | {"steps": (row["trajectory_final_metrics"] or {}).get("total_steps")}
                   for row in summary["attempts"]],
        "recorded_cost_usd": summary["available_total_cost_usd"],
    }
    ledger["attempts"].append(entry)
    totals = {"development_attempts": 0, "final_attempts": 0, "recorded_cost_usd": 0.0}
    for item in ledger["attempts"]:
        totals[item["allocation"] + "_attempts"] += item["fresh_model_attempts"]
        totals["recorded_cost_usd"] += item["recorded_cost_usd"]
    totals["fresh_model_attempts"] = totals["development_attempts"] + totals["final_attempts"]
    ledger["campaign_totals"] = totals
    LEDGER.write_text(json.dumps(ledger, indent=2) + "\n")
    print(json.dumps(entry, indent=2))


if __name__ == "__main__":
    main()
