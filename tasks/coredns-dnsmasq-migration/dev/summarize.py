#!/usr/bin/env python3
"""Summarize all trials of one Harbor job from recorded artifacts, without inferring metrics.

  uv run python tasks/coredns-dnsmasq-migration/dev/summarize.py            # the canonical five
  uv run python tasks/coredns-dnsmasq-migration/dev/summarize.py JOB_DIR    # any other job, printed only
"""
import json
import sys
from datetime import datetime
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
JOB = TASK / "artifacts/coredns-dnsmasq-migration-gemini"


def seconds(record):
    start, end = record.get("started_at"), record.get("finished_at")
    return round((datetime.fromisoformat(end.replace("Z", "+00:00")) -
                  datetime.fromisoformat(start.replace("Z", "+00:00"))).total_seconds(), 3) if start and end else None


def read(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def summarize(job, expected=None):
    trials = sorted((p for p in job.iterdir() if p.is_dir() and "__" in p.name),
                    key=lambda p: json.loads((p / "result.json").read_text())["started_at"])
    if expected is not None and len(trials) != expected:
        raise SystemExit(f"Expected exactly {expected} trials, found {len(trials)}")
    rows = []
    for number, trial in enumerate(trials, 1):
        result = json.loads((trial / "result.json").read_text())
        trajectory = read(trial / "agent/trajectory.json") or {}
        rewards = (result.get("verifier_result") or {}).get("rewards") or {}
        reward_file = trial / "verifier/reward.txt"
        recorded = float(reward_file.read_text()) if reward_file.exists() else None
        if recorded is not None and rewards and rewards.get("reward") != recorded:
            raise SystemExit(f"Inconsistent recorded rewards in {trial.name}")
        checks = read(trial / "verifier/checks.json") or {}
        runtime = read(trial / "verifier/runtime.json") or {}
        wrong = {group: f'{data["mismatches"]}/{data["comparisons"]}'
                 for group, data in (runtime.get("classes") or {}).items() if data["mismatches"]}
        metrics = result.get("agent_result") or {}
        exception = result.get("exception_info")
        rows.append({
            "attempt": number, "trial": trial.name,
            "reward": recorded,
            "verifier_status": checks.get("status"),
            "verifier_stage": checks.get("stage"),
            "verifier_diagnostic": checks.get("diagnostic"),
            "planned_comparisons": runtime.get("planned_comparisons"),
            "completed_comparisons": runtime.get("completed_comparisons"),
            "mismatched_comparisons": runtime.get("mismatched_comparisons"),
            "mismatched_classes": wrong,
            "whole_trial_seconds": seconds(result),
            "agent_phase_seconds": seconds(result.get("agent_execution") or {}),
            "verifier_seconds": seconds(result.get("verifier") or {}),
            "input_tokens": metrics.get("n_input_tokens"),
            "output_tokens": metrics.get("n_output_tokens"),
            "cached_tokens": metrics.get("n_cache_tokens"),
            "cost_usd": metrics.get("cost_usd"),
            "exception_type": (exception or {}).get("exception_type"),
            "exception_info": exception,
            "trajectory_final_metrics": trajectory.get("final_metrics"),
            "harbor_task_checksum": result.get("task_checksum"),
            "started_at": result["started_at"],
            "finished_at": result["finished_at"],
        })
    return {"job": job.name, "ordering": "chronological trial start time", "attempts": rows,
            "successes": sum(r["reward"] == 1 for r in rows),
            "available_total_cost_usd": sum(r["cost_usd"] for r in rows if r["cost_usd"] is not None),
            "cost_missing_attempts": [r["attempt"] for r in rows if r["cost_usd"] is None],
            "note": "Provider-reported/estimated harness usage is not proof of remaining account credit. "
                    "Whole-trial time includes setup, verification, and cleanup."}


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(json.dumps(summarize(Path(sys.argv[1]).resolve()), indent=2))
    else:
        summary = summarize(JOB, expected=5)
        (TASK / "dev/final-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        print(json.dumps(summary, indent=2))
