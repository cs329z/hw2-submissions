#!/usr/bin/env python3
"""Summarize a Harbor job of tally-port attempts for the report.

    uv run --no-project python tasks/tally-port/dev/summarize_runs.py JOB_DIR

Prints, per attempt: reward, cases passed, wall-clock time, agent steps,
prompt/completion tokens, whether the agent submitted or hit the timeout, and
which feature tags had failures.
"""

import json
import sys
from datetime import datetime
from pathlib import Path


def seconds(start, end):
    if not start or not end:
        return None
    fmt = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
    return (fmt(end) - fmt(start)).total_seconds()


def main():
    job = Path(sys.argv[1])
    trials = sorted((p for p in job.iterdir() if p.is_dir() and "__" in p.name),
                    key=lambda p: json.loads((p / "result.json").read_text()).get("started_at") or "")
    print("| # | trial | reward | cases | wall | agent | steps | prompt tok | compl tok | ended | failing tags |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for i, trial in enumerate(trials, 1):
        result = json.loads((trial / "result.json").read_text())
        rewards = (result.get("verifier_result") or {}).get("rewards") or {}
        agent = result.get("agent_result") or {}
        exec_info = result.get("agent_execution") or {}
        wall = seconds(result.get("started_at"), result.get("finished_at"))
        agent_wall = seconds(exec_info.get("started_at"), exec_info.get("finished_at"))
        exc = (result.get("exception_info") or {}).get("exception_type", "")
        steps = "?"
        traj = trial / "agent" / "trajectory.json"
        if traj.is_file():
            steps = sum(1 for s in json.loads(traj.read_text())["steps"] if s.get("source") == "agent")
        res_path = trial / "verifier" / "results.json"
        cases, failing = "?", ""
        if res_path.is_file():
            res = json.loads(res_path.read_text())
            cases = f"{res['passed']}/{res['total']}"
            failing = ", ".join(f"{t} {v['total'] - v['passed']}" for t, v in res.get("by_tag", {}).items()
                                if v["passed"] < v["total"] and t not in ("random", "errors"))
        print(f"| {i} | {trial.name} | {rewards.get('reward')} | {cases} | "
              f"{wall / 60:.1f}m | {agent_wall / 60 if agent_wall else 0:.1f}m | {steps} | "
              f"{agent.get('n_input_tokens')} | {agent.get('n_output_tokens')} | "
              f"{exc or 'submitted'} | {failing} |")


if __name__ == "__main__":
    main()
